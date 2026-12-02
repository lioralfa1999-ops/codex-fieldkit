function readDigest(payload) {
  const packet = JSON.parse(payload);
  const fields = Object.keys(packet).sort().join(",");
  if (fields !== "document_id,needs_review,summary" || typeof packet.document_id !== "string") {
    throw new Error("Unexpected digest record shape");
  }
  if (packet.summary !== null && typeof packet.summary !== "string") {
    throw new Error("Unexpected digest summary type");
  }
  if (packet.needs_review !== (packet.summary === null)) {
    throw new Error("Digest review flag disagrees with saved summary");
  }
  return packet;
}

const readers = new Map([["legacy-digest", readDigest]]);

export function readScheduledExport(reader, payload) {
  const read = readers.get(reader);
  if (!read) throw new Error(`Unknown scheduled reader ${reader}`);
  return read(payload);
}
