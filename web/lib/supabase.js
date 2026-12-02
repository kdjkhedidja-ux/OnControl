"use client";
import { createClient } from "@supabase/supabase-js";

// Public values (safe to ship to the browser). Override with env vars if needed.
export const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || "https://girpceoxxnnppdrzeoft.supabase.co";
const KEY = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || "sb_publishable_jQ5y8Kbguk7H4aiRF8wY8Q_YF6gDVpN";
export const API_URL = process.env.NEXT_PUBLIC_API_URL || "https://api-production-c95631a8.up.railway.app";

let client;
export function supabase() {
  if (!client) client = createClient(SUPABASE_URL, KEY, { auth: { persistSession: true, autoRefreshToken: true } });
  return client;
}
