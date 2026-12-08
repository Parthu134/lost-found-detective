export const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/$/, "");

export const SUPABASE_URL = (import.meta.env.VITE_SUPABASE_URL || "").trim();
export const SUPABASE_ANON_KEY = (import.meta.env.VITE_SUPABASE_ANON_KEY || "").trim();

export const CATEGORIES = [
  "Electronics",
  "ID Card",
  "Wallet",
  "Bag",
  "Bottle",
  "Book",
  "Keys",
  "Clothing",
  "Other",
];
