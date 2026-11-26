import { createReadStream } from "node:fs";
import { createInterface } from "node:readline";

interface Hit { path: string; status: number }

function parse(line: string): Hit {
  const [, , path, status] = line.split(" "); // ts method path status latency
  return { path, status: Number(status) };
}

async function main(file: string): Promise<void> {
  const errors = new Map<string, number>();
  for await (const line of createInterface({ input: createReadStream(file) })) {
    const hit = parse(line);
    if (hit.status >= 500) errors.set(hit.path, (errors.get(hit.path) ?? 0) + 1);
  }
  [...errors]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, 3)
    .forEach(([path, n]) => console.log(path, n));
}

main(process.argv[2]);
