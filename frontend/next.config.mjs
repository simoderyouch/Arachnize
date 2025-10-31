/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone', // Enable standalone output for Docker
  experimental: {
    outputFileTracingRoot: undefined, // Include all dependencies
  },
  webpack: (config, { isServer }) => {
    if (!isServer) {
      // Prevent client-side bundling of server-only modules
      config.resolve.fallback = {
        ...config.resolve.fallback,
        fs: false,
        path: false,
        crypto: false,
        cheerio: false,
        undici: false,
        puppeteer: false,
      };
      
      // Exclude server-only modules from client bundle
      config.externals = [
        ...(config.externals || []),
        'cheerio',
        'undici',
        'puppeteer',
      ];
    }
    
    // Server-side optimizations
    if (isServer) {
      config.externals = [
        ...(config.externals || []),
        'puppeteer',
      ];
    }
    
    return config;
  },
  // Updated configuration for Next.js 15
  serverExternalPackages: ['puppeteer', 'cheerio'],
};

export default nextConfig;
