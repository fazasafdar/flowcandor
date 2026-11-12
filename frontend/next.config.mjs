// The browser calls same-origin /api/* and Next.js forwards it to the FastAPI backend.
// This avoids CORS configuration and keeps the backend address out of client code.
const apiUrl = process.env.FLOWCANDOR_API_URL ?? "http://127.0.0.1:8000";

/** @type {import("next").NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiUrl}/api/:path*` }];
  },
};

export default nextConfig;
