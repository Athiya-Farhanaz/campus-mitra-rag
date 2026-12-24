/** @type {import('next').NextConfig} */
const BACKEND_URL = (
  process.env.BACKEND_URL || "http://127.0.0.1:5001"
).replace(/\/$/, "");

const nextConfig = {
  reactStrictMode: true,
  experimental: {
    proxyTimeout: 120_000,
  },
  async rewrites() {
    return [
      {
        source: "/api/backend/:path*",
        destination: `${BACKEND_URL}/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
