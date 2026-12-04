/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // The signing route (/api/sign) loads these from node_modules as-is instead of bundling them,
  // which avoids the same bug on the server.
  experimental: { serverComponentsExternalPackages: ["did-jwt", "did-jwt-vc", "uint8arrays", "multiformats"] },
  webpack: (config) => {
    // The `uint8arrays` library (used by did-jwt) exports a function named `toString`.
    // With module concatenation, the production minifier folds `ns.toString(x)` into the
    // string "[object Object]" and credential decoding breaks in the browser.
    config.optimization.concatenateModules = false;
    return config;
  },
};
module.exports = nextConfig;
