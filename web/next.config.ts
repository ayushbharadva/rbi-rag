import type { NextConfig } from "next";

// The browser only talks to this site. Next passes /api on to Python, so no CORS and no public API address.
const config: NextConfig = {
  output: "standalone",
  compress: false, // compression would hold back the streamed words
  rewrites: async () => [
    { source: "/api/:path*", destination: `${process.env.API_URL ?? "http://127.0.0.1:8100"}/api/:path*` },
  ],
};

export default config;
