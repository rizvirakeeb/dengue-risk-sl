import type { NextConfig } from "next";

// The browser calls /api/... on this site and Next.js passes it to the FastAPI backend.
// To use a local backend: API_URL=http://127.0.0.1:8000 npm run dev
const API_URL = process.env.API_URL ?? "https://dengue-risk-sl.vercel.app";

const config: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default config;
