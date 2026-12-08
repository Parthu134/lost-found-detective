import { rgbCss } from "../../utils/formatters";

export function ColorChip({ rgb, label = "Dominant color" }) {
  if (!rgb) return null;
  return (
    <span className="color-chip">
      <i style={{ background: rgbCss(rgb) }} />
      {label}
    </span>
  );
}
