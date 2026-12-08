// Strips Indonesian & international academic titles/degrees for compact UI labels
// while keeping co-lecturer separators intact.
// Example:
// "Prof. Dr. Nalen, S.Kom., M.T. & Rafi Busthami, S.T., M.Cs." -> "Nalen & Rafi Busthami"

const LEADING_TITLE_RE =
  /^(?:(?:Assoc\.|Asst\.)\s+)?(?:Prof|Dr|Ir|Drs|Dra|H|Hj|Eng|Tech|Phil|Sc|Med)\.?\s+/i;

const DEGREE_SUFFIX_RE =
  /^(?:S\.?\s*(?:Kom|T|Si|E|H|Pd|Stat|Tr\.?\s*Kom|Sos|Psi|Ked|Farm|Gz|Kep|P|Pt|Pi|Hut|IP|IKom|MB|Mn|Ak|Ds|Sn|Hum|Ag|Th|Fil)\.?|M\.?\s*(?:T|Cs|Eng|Sc|Kom|Si|BA|B\.A|M|A|S|Pd|H|Hum|Kn|Kes|Ak|Stat|Psi|Sn|Ds|B|TI|IT|E|Ec|Agr|P|Pt|Pi|Hut|Farm)\.?|Ph\.?\s*D\.?|D\.?\s*(?:Eng|Sc|Tech|Phil)\.?|Dr\.?\s*(?:Eng|Sc|Tech|Phil)\.?|B\.?\s*(?:Sc|Eng|A|Com|Tech)\.?|IPU|IPM|IPP|ASEAN\s+Eng\.?|APEC\s+Eng\.?|MBA|MSc|MEng|MT|MCs|ST|SKom|SE|SH|MM|MA|MS|Apt|Ns|Ak|CA|CPA|CFA|CISA|CISSP|PMP|CEng|PE)\.?$/i;

function stripSingleLecturer(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return "";

  // 1. Remove trailing comma-separated degree tokens (or anything after the first degree comma).
  const commaParts = trimmed.split(",").map((part) => part.trim()).filter(Boolean);
  const nameParts: string[] = [];
  for (let i = 0; i < commaParts.length; i += 1) {
    const part = commaParts[i];
    if (i > 0 && DEGREE_SUFFIX_RE.test(part)) {
      // Once we hit an academic degree suffix, remaining comma segments are also degrees/post-nominals.
      break;
    }
    nameParts.push(part);
  }

  let cleaned = nameParts.join(", ").trim();

  // 2. Strip leading academic/honorific prefixes repeatedly (e.g. "Prof. Dr. Eng. Ir. ").
  let prev = "";
  while (cleaned !== prev) {
    prev = cleaned;
    cleaned = cleaned.replace(LEADING_TITLE_RE, "").trim();
  }

  // 3. Strip any stray trailing degree tokens separated by spaces without commas (e.g. "Budi Ph.D.").
  const words = cleaned.split(/\s+/);
  while (words.length > 1 && DEGREE_SUFFIX_RE.test(words[words.length - 1])) {
    words.pop();
  }
  cleaned = words.join(" ").replace(/[,\s]+$/, "").trim();

  return cleaned || trimmed;
}

export function formatLecturerDisplay(name: string): string {
  const trimmed = name.trim();
  if (!trimmed || trimmed.toLowerCase() === "all") return trimmed || "All";

  // Preserve co-lecturer separators (&, /, ;, " and ", " dan ").
  const segments = trimmed.split(/(\s*(?:&|\/|;|\band\b|\bdan\b)\s*)/i);
  const formatted = segments
    .map((segment, index) => (index % 2 === 1 ? segment.replace(/\s+/g, " ") : stripSingleLecturer(segment)))
    .join("")
    .replace(/\s+/g, " ")
    .trim();

  return formatted || trimmed;
}
