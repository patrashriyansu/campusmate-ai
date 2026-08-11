# 🔑 Google OAuth 2.0 / OIDC Setup Guide for CampusMate AI

This guide walks you through creating official **Google Cloud OAuth 2.0 Credentials** (Client ID & Client Secret) and configuring them in CampusMate AI for production & local development.

---

## Step 1: Create a Project in Google Cloud Console

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Click **Select a project** at the top bar -> Click **New Project**.
3. Project Name: `CampusMate AI`.
4. Click **Create**.

---

## Step 2: Configure OAuth Consent Screen

1. In the left sidebar, navigate to **APIs & Services** -> **OAuth consent screen**.
2. Select **External** user type -> Click **Create**.
3. Fill in App Information:
   - **App name**: `CampusMate AI`
   - **User support email**: Your email address
   - **Developer contact information**: Your email address
4. Click **Save and Continue**.
5. **Scopes**: Click **Add or Remove Scopes**:
   - Select `.../auth/userinfo.email`
   - Select `.../auth/userinfo.profile`
   - Select `openid`
6. Click **Save and Continue**.
7. **Test users**: Add your Google email address as a test user if the app status is Testing.
8. Click **Save and Continue**.

---

## Step 3: Create OAuth 2.0 Client Credentials

1. Navigate to **APIs & Services** -> **Credentials**.
2. Click **+ Create Credentials** at the top -> Select **OAuth client ID**.
3. **Application type**: Select **Web application**.
4. **Name**: `CampusMate AI Web Client`.
5. **Authorized JavaScript origins**:
   - `http://localhost:5173`
   - `http://localhost:5174`
   - `https://campusmate-ai-blush.vercel.app` (Your production Vercel URL)
6. **Authorized redirect URIs**:
   - `http://localhost:5173/auth/callback/google`
   - `http://localhost:5174/auth/callback/google`
   - `https://campusmate-ai-blush.vercel.app/auth/callback/google`
7. Click **Create**.

A dialog will pop up showing your **Client ID** and **Client Secret**.

---

## Step 4: Add Secrets to Environment (.env)

Open `backend/.env` (or configure Environment Variables on Render / Vercel):

```env
# Google OAuth 2.0 Credentials
GOOGLE_CLIENT_ID=your_actual_google_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_actual_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:5173/auth/callback/google
```

For Production on Render:
Set `GOOGLE_REDIRECT_URI=https://campusmate-ai-blush.vercel.app/auth/callback/google`.

---

## Step 5: Test the Complete Flow

1. Restart your backend server (`uvicorn app.main:app`).
2. Open CampusMate AI at `http://localhost:5173/login`.
3. Click **"Continue with Google"**.
4. You will be redirected to `accounts.google.com`.
5. Log in with your Google account & grant consent.
6. Google will redirect back to `/auth/callback/google?code=...`.
7. Your backend exchanges the code, verifies your identity, creates/links your account in the database, and logs you into your Dashboard!
