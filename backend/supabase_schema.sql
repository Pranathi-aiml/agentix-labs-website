-- AGENTIX LABS - Safe Idempotent Supabase PostgreSQL Schema & RLS Policies
-- Run this script in your Supabase Dashboard -> SQL Editor.
-- Safe to re-run: uses IF NOT EXISTS / safe ALTER statements and preserves existing rows.

-- 1. User Profiles table linked to Supabase auth.users UUID (never stores passwords)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  full_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  phone TEXT NOT NULL DEFAULT '',
  role TEXT NOT NULL DEFAULT 'user',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS phone TEXT NOT NULL DEFAULT '';
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT 'user';
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can view own profile" ON public.profiles;
CREATE POLICY "Users can view own profile"
  ON public.profiles
  FOR SELECT
  TO authenticated
  USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users can insert own profile" ON public.profiles;
CREATE POLICY "Users can insert own profile"
  ON public.profiles
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = id);

DROP POLICY IF EXISTS "Users can update own profile" ON public.profiles;
CREATE POLICY "Users can update own profile"
  ON public.profiles
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = id)
  WITH CHECK (auth.uid() = id);

-- Automatic profile creation trigger when a Supabase Auth user signs up
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
  INSERT INTO public.profiles (id, full_name, email, phone)
  VALUES (
    NEW.id,
    COALESCE(NEW.raw_user_meta_data->>'full_name', split_part(NEW.email, '@', 1)),
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'phone', '')
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- 2. Contact Enquiries table (public users cannot read enquiries)
CREATE TABLE IF NOT EXISTS public.contact_enquiries (
  id BIGSERIAL PRIMARY KEY,
  full_name TEXT NOT NULL,
  email TEXT NOT NULL,
  phone TEXT NOT NULL,
  subject TEXT NOT NULL DEFAULT '',
  service TEXT NOT NULL DEFAULT 'other',
  message TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'new',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.contact_enquiries ENABLE ROW LEVEL SECURITY;

-- Allow backend or anonymous client inserts ONLY; block all public SELECT/UPDATE/DELETE
DROP POLICY IF EXISTS "Anyone can submit contact enquiry" ON public.contact_enquiries;
CREATE POLICY "Anyone can submit contact enquiry"
  ON public.contact_enquiries
  FOR INSERT
  TO anon, authenticated
  WITH CHECK (true);

-- 3. Portfolio Projects table (public read for published projects only)
CREATE TABLE IF NOT EXISTS public.portfolio_projects (
  id BIGSERIAL PRIMARY KEY,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  description TEXT NOT NULL,
  technologies TEXT NOT NULL DEFAULT '',
  image_url TEXT NOT NULL DEFAULT 'images/preview-website.svg',
  project_url TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'demonstration',
  is_published BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.portfolio_projects ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public can view published projects" ON public.portfolio_projects;
CREATE POLICY "Public can view published projects"
  ON public.portfolio_projects
  FOR SELECT
  TO anon, authenticated
  USING (is_published = TRUE);

-- 4. Client Testimonials table (public read for approved & published reviews only)
CREATE TABLE IF NOT EXISTS public.testimonials (
  id BIGSERIAL PRIMARY KEY,
  client_name TEXT NOT NULL,
  client_designation TEXT NOT NULL DEFAULT '',
  company_name TEXT NOT NULL DEFAULT '',
  feedback TEXT NOT NULL,
  rating INTEGER NOT NULL DEFAULT 5 CHECK (rating BETWEEN 1 AND 5),
  client_photo_url TEXT NOT NULL DEFAULT '',
  review_date TEXT NOT NULL DEFAULT '',
  is_approved BOOLEAN NOT NULL DEFAULT FALSE,
  is_published BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.testimonials ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public can view approved published testimonials" ON public.testimonials;
CREATE POLICY "Public can view approved published testimonials"
  ON public.testimonials
  FOR SELECT
  TO anon, authenticated
  USING (is_approved = TRUE AND is_published = TRUE);

-- 5. Company Branding table
CREATE TABLE IF NOT EXISTS public.site_branding (
  id BIGSERIAL PRIMARY KEY,
  company_name TEXT NOT NULL DEFAULT 'AGENTIX LABS',
  tagline TEXT NOT NULL DEFAULT 'POWERING WITH AI',
  contact_email TEXT NOT NULL DEFAULT 'contact.agentixlabs@gmail.com',
  contact_phone TEXT NOT NULL DEFAULT '+91 9347176017',
  office_address TEXT NOT NULL DEFAULT 'Karimnagar, Telangana, India',
  linkedin_url TEXT NOT NULL DEFAULT '',
  instagram_url TEXT NOT NULL DEFAULT 'https://www.instagram.com/agentix_labs?gwpx=MXB6enN3eDdlbnExZw==',
  x_url TEXT NOT NULL DEFAULT '',
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.site_branding ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public can view branding" ON public.site_branding;
CREATE POLICY "Public can view branding"
  ON public.site_branding
  FOR SELECT
  TO anon, authenticated
  USING (true);
