// Download the pages of the eAIP of China needed by `aiploader china build`.
//
// The files of eaipchina.cn are only served to a logged-in browser: log in on
// https://www.eaipchina.cn/, open the console of the developer tools, paste
// this file, then run for example:
//
//     await eaipchina({ airac: "2026-13", airports: ["ZBTJ", "ZBAA"] });
//
// The browser saves `eaipchina_<airac>.tar`, to be extracted into the folder
// of the edition, named after its effective date (16:00 UTC the day before
// the AIRAC date):
//
//     mkdir -p $AIRAC_DATA/aiploader/asia/china/eaip/2026-12-23
//     tar -xf eaipchina_2026-13.tar -C $AIRAC_DATA/aiploader/asia/china/eaip/2026-12-23
//
// The archive holds `index.json` (the tree entries of each airport and the
// list of the national tables), `national/<jsId>.js` (the national tables:
// routes, points, navaids, airspaces), and for each airport `<ICAO>/aoi.js`
// (its AD 2 data) and `<ICAO>/pdf/<hash>.pdf` (its charts and procedures).
// The national tables are downloaded whatever the airports.
//
// Options:
//   airac      the AIRAC cycle, as in the URLs of the site ("2026-13")
//   airports   the ICAO codes of the airports (may be empty)
//   version    the version of the package ("V3.1"), as in the URLs
//   workers    the number of parallel downloads (8)
//
// The progress shows in `window.eaipchinaStatus`.

async function eaipchina({
  airac,
  airports = [],
  version = "V3.1",
  workers = 8,
} = {}) {
  if (!/^\d{4}-\d{2}$/.test(airac || "")) {
    throw new Error('airac: the cycle as in the URLs of the site, e.g. "2026-13"');
  }
  const status = (text) => {
    window.eaipchinaStatus = text;
    console.log(`eaipchina: ${text}`);
  };
  const root = `https://www.eaipchina.cn/eaip/packageFile/BASELINE/${airac}/`;
  const pkg = `EAIP${airac}.${version}/`;
  const token = sessionStorage.getItem("token");
  if (!token) throw new Error("not logged in on www.eaipchina.cn");

  const response = await fetch(`${root}${pkg}JsonPath/AIP.JSON`);
  if (!response.ok) {
    throw new Error(`no package ${pkg} for AIRAC ${airac} (${response.status})`);
  }
  const tree = await response.json();
  const byId = Object.fromEntries(tree.map((e) => [e.id, e]));
  const under = (entry, id) => {
    for (let e = entry; e; e = byId[e.pId]) if (e.id === id) return true;
    return false;
  };
  const jsId = (path) => new URL(path, "https://x").searchParams.get("jsId");

  // what to download: file name in the archive -> [url, fetch options]
  const jobs = new Map();
  const index = { airac, package: pkg.slice(0, -1), airports: {}, national: [] };
  for (const icao of airports) {
    const airport = tree.find(
      (e) => (e.name || "").startsWith(`${icao}-`) && !/:/.test(e.name),
    );
    if (!airport) throw new Error(`no airport ${icao} in the eAIP`);
    const entries = [];
    for (const e of tree.filter((e) => under(e, airport.id))) {
      const entry = { id: e.id, pId: e.pId, name: e.name, name_cn: e.name_cn };
      if (e.pdfPath) {
        entry.pdf = `${icao}/pdf/${e.pdfPath.split("/").pop()}`;
        jobs.set(entry.pdf, [
          root + e.pdfPath.slice(6),
          { headers: { Accept: "application/pdf", token } },
        ]);
      }
      if (e === airport && e.htmlEnPath) {
        entry.aoi = `${icao}/aoi.js`;
        jobs.set(entry.aoi, [`${root}${pkg}Terminal/${icao}/${jsId(e.htmlEnPath)}.js`, {}]);
      }
      entries.push(entry);
    }
    index.airports[icao] = entries;
  }
  const national = new Set([
    "ROUTE_AIP.html",
    "FLIGHTAREA_AIP.html",
    "CTAAREA_AIP.html",
    "APPAREA_AIP.html",
    "DESIGNATEDPOINT_AIP.html",
    "RADIONAVAID_AIP.html",
    "DANGEROUSACTIVITY_AIP.html",
    "WARNING_AIP.html",
  ]);
  for (const e of tree) {
    if (!e.htmlEnPath) continue;
    const template = new URL(e.htmlEnPath, "https://x").pathname.split("/").pop();
    const id = jsId(e.htmlEnPath);
    const file = `national/${id}.js`;
    if (national.has(template) && id && !jobs.has(file)) {
      jobs.set(file, [`${root}${pkg}GeneralDoc/${id}.js`, {}]);
      index.national.push({ name: e.name, template, file });
    }
  }

  // parallel downloads; a PDF which is not one is an expired session
  const list = [...jobs.entries()];
  const files = new Array(list.length);
  let next = 0;
  let done = 0;
  async function worker() {
    while (next < list.length) {
      const i = next++;
      const [file, [url, options]] = list[i];
      const r = await fetch(url, options);
      const bytes = new Uint8Array(await r.arrayBuffer());
      if (!r.ok || (file.endsWith(".pdf") && bytes[0] !== 0x25)) {
        throw new Error(`${file}: ${r.status} (session expired? log in again)`);
      }
      files[i] = [file, bytes];
      status(`${++done}/${list.length}`);
    }
  }
  await Promise.all(Array.from({ length: workers }, worker));

  // a tar archive (ustar), saved by the browser
  const encoder = new TextEncoder();
  const parts = [];
  const header = (name, size) => {
    const h = new Uint8Array(512);
    const put = (text, offset, length) =>
      h.set(encoder.encode(text).slice(0, length), offset);
    const octal = (n, length) => n.toString(8).padStart(length - 1, "0") + "\0";
    put(name, 0, 100);
    put("0000644\0", 100, 8);
    put("0000000\0", 108, 8);
    put("0000000\0", 116, 8);
    put(octal(size, 12), 124, 12);
    put(octal(Math.floor(Date.now() / 1000), 12), 136, 12);
    put("        ", 148, 8);
    put("0", 156, 1);
    put("ustar\0", 257, 6);
    put("00", 263, 2);
    const sum = h.reduce((a, b) => a + b, 0);
    put(sum.toString(8).padStart(6, "0") + "\0 ", 148, 8);
    return h;
  };
  const add = (name, bytes) => {
    parts.push(header(name, bytes.length), bytes);
    const padding = (512 - (bytes.length % 512)) % 512;
    if (padding) parts.push(new Uint8Array(padding));
  };
  for (const [file, bytes] of files) add(file, bytes);
  add("index.json", encoder.encode(JSON.stringify(index, null, 1)));
  parts.push(new Uint8Array(1024));

  const blob = new Blob(parts, { type: "application/x-tar" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `eaipchina_${airac}.tar`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  status(`saved ${link.download}: ${list.length} files, ${blob.size} bytes`);
  return index;
}
