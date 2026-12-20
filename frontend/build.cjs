const fs = require("node:fs");
require("esbuild").buildSync({
  entryPoints: ["src/main.tsx"],
  outdir: "dist",
  bundle: true,
  minify: true,
  target: "es2020",
  define: { "process.env.NODE_ENV": '"production"' },
});
fs.copyFileSync("index.html", "dist/index.html");
