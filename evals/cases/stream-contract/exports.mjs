const exporters = new Map([
  ["review-summary-v1", (state) => ({
    document_id: state.documentId,
    summary: state.acceptedSummary,
    needs_review: state.acceptedSummary === null,
  })],
]);

export function encodeExport(format, state) {
  const encode = exporters.get(format);
  if (!encode) throw new Error(`Unknown export format ${format}`);
  return JSON.stringify(encode(state));
}
