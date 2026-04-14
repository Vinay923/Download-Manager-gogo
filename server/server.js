import express from "express";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const app = express();
const PORT = 8000;

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

//test file
const FILE_PATH = path.join(__dirname, "dummyfile.zip");

// speed limit (bytes per second)
const SPEED_LIMIT = 1 * 1024; // 5 KB/s

app.head("/download", (req, res) => {
  const stat = fs.statSync(FILE_PATH);

  res.set({
    "Content-Length": stat.size,
    "Content-Type": "application/octet-stream",
  });

  res.end();
});


app.get("/download", (req, res) => {
  const stat = fs.statSync(FILE_PATH);
  const total = stat.size;

  let start = 0;
  let end = total - 1;


  const range = req.headers.range;
  if (range) {
    const parts = range.replace(/bytes=/, "").split("-");
    start = parseInt(parts[0], 10);
    end = parts[1] ? parseInt(parts[1], 10) : end;

    res.status(206);
    res.set({
      "Content-Range": `bytes ${start}-${end}/${total}`,
      "Accept-Ranges": "bytes",
      "Content-Length": end - start + 1,
      "Content-Type": "application/octet-stream",
    });
  } else {
    res.set({
      "Content-Length": total,
      "Content-Type": "application/octet-stream",
    });
  }

  const stream = fs.createReadStream(FILE_PATH, {
  start,
  end,
  highWaterMark: 1024 // 1 KB chunks
});

  // Throttle logic
  let sentBytes = 0;

  stream.on("data", chunk => {
    stream.pause();

    sentBytes += chunk.length;

    res.write(chunk);

    setTimeout(() => {
      stream.resume();
    }, (chunk.length / SPEED_LIMIT) * 1000);
  });

  stream.on("end", () => res.end());
});





app.listen(PORT, () => {
  console.log(`Server running at http://localhost:${PORT}`);
});