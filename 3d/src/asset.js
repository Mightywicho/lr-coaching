/* TalktoFit 3D Exercises, licencia MIT, (c) 2026 Mustafa Cihat Aykas. Pasado de TypeScript a JavaScript. */
/** Reads the files described in docs/FORMAT.md. */
export class Asset {
    header;
    bytes;
    start;
    constructor(header, bytes, start = 0) {
        this.header = header;
        this.bytes = bytes;
        this.start = start;
    }
    has(key) {
        return key in this.header.layout;
    }
    array(key, Type) {
        const span = this.header.layout[key];
        if (!span)
            throw new Error(`Missing section "${key}"`);
        const [offset, size] = span;
        const from = this.start + offset;
        if (offset < 0 || from + size > this.bytes.byteLength || size % Type.BYTES_PER_ELEMENT) {
            throw new Error(`Damaged section "${key}"`);
        }
        return new Type(this.bytes, from, size / Type.BYTES_PER_ELEMENT);
    }
    floats(key) {
        return this.array(key, Float32Array);
    }
}
/** A clip is one file: "TTF1", the payload offset, a JSON header, the payload. */
export function readClip(bytes) {
    const view = new DataView(bytes);
    if (bytes.byteLength < 16 || view.getUint32(0) !== 0x54544631)
        throw new Error('Not a TTF1 clip');
    const start = view.getUint32(4, true);
    if (start < 16 || start % 16 || start >= bytes.byteLength)
        throw new Error('Damaged TTF1 clip');
    const header = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 8, start - 8)));
    return new Asset(header, bytes, start);
}
/* Cambio de la app: cuenta los bytes que van llegando, para enseñar un avance de verdad, y abre los .bin, que se
   guardan con gzip (GitHub Pages no comprime binarios y así pesan alrededor de 40 % menos). */
export const descarga = { bytes: 0, aviso: null };
async function get(url, signal) {
    const response = await fetch(url, { signal });
    if (!response.ok)
        throw new Error(`${response.status} for ${url}`);
    const lector = response.body.getReader(), partes = [];
    for (;;) {
        const { done, value } = await lector.read();
        if (done)
            break;
        partes.push(value);
        descarga.bytes += value.length;
        descarga.aviso?.(descarga.bytes);
    }
    const junto = new Blob(partes);
    return new Response(url.endsWith('.bin') ? junto.stream().pipeThrough(new DecompressionStream('gzip')) : junto);
}
/** Fetches clips, and keeps the rigs and equipment that many clips share. */
export class Library {
    base;
    shared = new Map();
    constructor(base) {
        this.base = base;
    }
    async clip(id, sex, signal) {
        return readClip(await (await get(`${this.base}/clips/${id}-${sex}.bin`, signal)).arrayBuffer());
    }
    rig(name) {
        return this.pair('esqueletos', name);
    }
    equipment(name) {
        return this.pair('equipos', name);
    }
    skin(sex) {
        return `${this.base}/pieles/${sex}.jpg`;
    }
    pair(folder, name) {
        const path = `${this.base}/${folder}/${name}`;
        let asset = this.shared.get(path);
        if (!asset) {
            asset = Promise.all([
                get(`${path}.json`).then((r) => r.json()),
                get(`${path}.bin`).then((r) => r.arrayBuffer()),
            ]).then(([header, bytes]) => new Asset(header, bytes));
            // A failed download may be tried again.
            asset.catch(() => this.shared.delete(path));
            this.shared.set(path, asset);
        }
        return asset;
    }
}
