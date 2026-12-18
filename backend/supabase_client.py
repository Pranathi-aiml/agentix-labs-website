"""Server-side Supabase Auth and PostgREST integration helper."""

import httpx


class SupabaseError(Exception):
    """Error raised when a Supabase Auth or REST API call fails."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class SupabaseClient:
    """Thin, explicit HTTPS wrapper for Supabase Auth (GoTrue) and PostgREST."""

    def __init__(self, url, anon_key, service_role_key=""):
        self.url = (url or "").rstrip("/")
        self.anon_key = (anon_key or "").strip()
        self.service_role_key = (service_role_key or "").strip()

    @property
    def auth_configured(self):
        return bool(self.url and self.anon_key)

    @property
    def service_configured(self):
        return bool(self.url and self.service_role_key)

    def _headers(self, api_key, bearer_token=None, extra=None):
        headers = {
            "apikey": api_key,
            "Content-Type": "application/json",
        }
        if bearer_token:
            headers["Authorization"] = f"Bearer {bearer_token}"
        else:
            headers["Authorization"] = f"Bearer {api_key}"
        if extra:
            headers.update(extra)
        return headers

    def _parse_error(self, response, fallback):
        try:
            data = response.json()
            return (
                data.get("msg")
                or data.get("error_description")
                or data.get("message")
                or data.get("error")
                or fallback
            )
        except Exception:
            return fallback

    def _request(self, method, path, api_key, bearer_token=None, json_body=None, params=None, extra_headers=None):
        if not self.url or not api_key:
            raise SupabaseError("Supabase credentials are not configured.", 503)

        endpoint = f"{self.url}{path}"
        headers = self._headers(api_key, bearer_token=bearer_token, extra=extra_headers)
        try:
            with httpx.Client(timeout=12.0) as client:
                response = client.request(
                    method,
                    endpoint,
                    headers=headers,
                    json=json_body,
                    params=params,
                )
        except httpx.RequestError as exc:
            raise SupabaseError(f"Unable to reach Supabase service: {exc.__class__.__name__}", 502) from exc

        if response.status_code >= 400:
            raise SupabaseError(
                self._parse_error(response, f"Supabase request failed ({response.status_code})."),
                response.status_code,
            )

        if not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            return None

    # ---------- Auth Operations ----------
    def sign_up(self, email, password, full_name, phone="", redirect_to=None):
        payload = {
            "email": email,
            "password": password,
            "data": {"full_name": full_name, "phone": phone},
        }
        if redirect_to:
            payload["options"] = {"email_redirect_to": redirect_to}
        return self._request("POST", "/auth/v1/signup", self.anon_key, json_body=payload)

    def sign_in_with_password(self, email, password):
        return self._request(
            "POST",
            "/auth/v1/token",
            self.anon_key,
            params={"grant_type": "password"},
            json_body={"email": email, "password": password},
        )

    def get_user(self, access_token):
        return self._request("GET", "/auth/v1/user", self.anon_key, bearer_token=access_token)

    def sign_out(self, access_token):
        return self._request("POST", "/auth/v1/logout", self.anon_key, bearer_token=access_token)

    def resend_verification(self, email, redirect_to=None):
        payload = {"type": "signup", "email": email}
        if redirect_to:
            payload["options"] = {"email_redirect_to": redirect_to}
        return self._request("POST", "/auth/v1/resend", self.anon_key, json_body=payload)

    def reset_password_for_email(self, email, redirect_to=None):
        payload = {"email": email}
        if redirect_to:
            payload["redirect_to"] = redirect_to
        return self._request("POST", "/auth/v1/recover", self.anon_key, json_body=payload)

    # ---------- RLS-Protected User Profile Operations ----------
    def get_own_profile(self, user_id, access_token):
        rows = self._request(
            "GET",
            "/rest/v1/profiles",
            self.anon_key,
            bearer_token=access_token,
            params={"id": f"eq.{user_id}", "select": "*"},
        )
        return rows[0] if rows else None

    def upsert_own_profile(self, profile_payload, access_token):
        rows = self._request(
            "POST",
            "/rest/v1/profiles",
            self.anon_key,
            bearer_token=access_token,
            json_body=profile_payload,
            extra_headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        )
        return rows[0] if rows else None

    def update_own_profile(self, user_id, updates, access_token):
        rows = self._request(
            "PATCH",
            "/rest/v1/profiles",
            self.anon_key,
            bearer_token=access_token,
            params={"id": f"eq.{user_id}"},
            json_body=updates,
            extra_headers={"Prefer": "return=representation"},
        )
        return rows[0] if rows else None

    # ---------- Server-Side Service Role Operations ----------
    def admin_upsert_profile(self, profile_payload):
        api_key = self.service_role_key or self.anon_key
        rows = self._request(
            "POST",
            "/rest/v1/profiles",
            api_key,
            json_body=profile_payload,
            extra_headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        )
        return rows[0] if rows else None

    def admin_list_profiles(self, search=""):
        if not self.service_configured:
            raise SupabaseError("SUPABASE_SERVICE_ROLE_KEY is required to list user profiles.", 503)
        params = {"select": "*", "order": "created_at.desc"}
        if search:
            params["or"] = f"(full_name.ilike.*{search}*,email.ilike.*{search}*,phone.ilike.*{search}*)"
        return self._request("GET", "/rest/v1/profiles", self.service_role_key, params=params) or []

    def admin_update_profile_role(self, user_id, role):
        if not self.service_configured:
            raise SupabaseError("SUPABASE_SERVICE_ROLE_KEY is required to manage user roles.", 503)
        rows = self._request(
            "PATCH",
            "/rest/v1/profiles",
            self.service_role_key,
            params={"id": f"eq.{user_id}"},
            json_body={"role": role},
            extra_headers={"Prefer": "return=representation"},
        )
        return rows[0] if rows else None

    def insert_contact_enquiry(self, enquiry_payload):
        api_key = self.service_role_key or self.anon_key
        extra = {"Prefer": "return=representation"} if self.service_role_key else {"Prefer": "return=minimal"}
        rows = self._request(
            "POST",
            "/rest/v1/contact_enquiries",
            api_key,
            json_body=enquiry_payload,
            extra_headers=extra,
        )
        if isinstance(rows, list) and rows:
            return rows[0]
        return enquiry_payload

    def admin_list_enquiries(self, search="", status="", service=""):
        if not self.service_configured:
            raise SupabaseError("SUPABASE_SERVICE_ROLE_KEY is required to read contact enquiries.", 503)
        params = {"select": "*", "order": "created_at.desc"}
        if status:
            params["status"] = f"eq.{status}"
        if service:
            params["service"] = f"eq.{service}"
        if search:
            params["or"] = (
                f"(full_name.ilike.*{search}*,email.ilike.*{search}*,"
                f"phone.ilike.*{search}*,subject.ilike.*{search}*,message.ilike.*{search}*)"
            )
        return self._request("GET", "/rest/v1/contact_enquiries", self.service_role_key, params=params) or []

    def admin_update_enquiry_status(self, enquiry_id, new_status):
        if not self.service_configured:
            raise SupabaseError("SUPABASE_SERVICE_ROLE_KEY is required to update enquiries.", 503)
        rows = self._request(
            "PATCH",
            "/rest/v1/contact_enquiries",
            self.service_role_key,
            params={"id": f"eq.{enquiry_id}"},
            json_body={"status": new_status},
            extra_headers={"Prefer": "return=representation"},
        )
        return rows[0] if rows else None

    def check_table_health(self):
        """Check whether Supabase REST endpoint and expected tables are reachable."""
        if not self.auth_configured:
            return {"reachable": False, "reason": "Missing SUPABASE_URL or SUPABASE_ANON_KEY"}

        key = self.service_role_key or self.anon_key
        tables = {}
        for tbl in ("profiles", "contact_enquiries"):
            try:
                self._request("GET", f"/rest/v1/{tbl}", key, params={"select": "id", "limit": "1"})
                tables[tbl] = "ready"
            except SupabaseError as exc:
                tables[tbl] = f"error ({exc.status_code})"
        return {"reachable": True, "tables": tables}


def get_supabase_client(app):
    """Build a SupabaseClient from Flask app config."""
    return SupabaseClient(
        url=app.config.get("SUPABASE_URL", ""),
        anon_key=app.config.get("SUPABASE_ANON_KEY", ""),
        service_role_key=app.config.get("SUPABASE_SERVICE_ROLE_KEY", ""),
    )
