class JsonLineParser {
  constructor() {
    this.buffer = "";
  }

  push(chunk) {
    this.buffer += String(chunk);
    const lines = this.buffer.split(/\r?\n/);
    this.buffer = lines.pop() || "";
    return lines.flatMap((line) => {
      const trimmed = line.trim();
      if (!trimmed) return [];
      try {
        return [JSON.parse(trimmed)];
      } catch {
        return [];
      }
    });
  }

  flush() {
    const final = this.buffer.trim();
    this.buffer = "";
    if (!final) return [];
    try {
      return [JSON.parse(final)];
    } catch {
      return [];
    }
  }
}

module.exports = { JsonLineParser };
