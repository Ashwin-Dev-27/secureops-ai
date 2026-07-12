/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',       // static export for container serving
  trailingSlash: true,
  images: { unoptimized: true },
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  },
}

module.exports = nextConfig
