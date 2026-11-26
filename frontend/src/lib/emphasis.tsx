import type { ReactNode } from "react";

const EMPHASIS = /\*([^*\n]+)\*/g;

/**
 * Turn Boericke's *italic* markers into <em> elements. Everything else stays plain
 * text (React escapes it), so source text can never inject HTML.
 */
export function renderEmphasis(text: string): ReactNode[] {
  const parts: ReactNode[] = [];
  let last = 0;
  for (const match of text.matchAll(EMPHASIS)) {
    if (match.index > last) parts.push(text.slice(last, match.index));
    parts.push(<em key={match.index}>{match[1]}</em>);
    last = match.index + match[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}
