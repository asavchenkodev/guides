// Structural typing, null safety and the any/unknown escape hatches, checked by tsc --strict.
interface Hit { path: string; status: number }

function isError(h: Hit): boolean { return h.status >= 500; }

const fromJson = { path: "/api/cart", status: 503, latencyMs: 87 };
isError(fromJson);                      // OK: it has the shape of a Hit (structural typing)

const cache = new Map<string, Hit>();
const cached = cache.get("/api/cart");  // type is Hit | undefined
isError(cached);                        // error: may be undefined

const raw: any = JSON.parse('{"path": "/api/cart"}');
isError(raw);                           // compiles: any switches checking off

const safe: unknown = JSON.parse('{"path": "/api/cart"}');
isError(safe);                          // error: unknown must be narrowed first

isError({ path: "/x", status: "500" }); // error: string is not number
