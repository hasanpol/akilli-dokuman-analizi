import {
  GlassButton,
  type GlassButtonProps,
} from "../liquid-glass/glass-button";
import { GlassInput, type GlassInputProps } from "../liquid-glass/glass-input";
import { GlassToaster } from "../liquid-glass/glass-toast";
import { strings } from "@/lib/strings";
export { GlassTabs as Tabs } from "../liquid-glass/glass-tabs";
export { GlassSelect as Select } from "../liquid-glass/glass-select";
export { toast } from "../liquid-glass/glass-toast";

export function PrimaryButton(props: GlassButtonProps) {
  return (
    <GlassButton
      material="tinted"
      className="bg-[#01692c] text-white"
      {...props}
    />
  );
}
export function SearchInput(props: GlassInputProps) {
  return (
    <GlassInput
      placeholder={strings.search}
      aria-label={strings.search}
      clearable
      clearLabel={strings.clear}
      {...props}
    />
  );
}
export function Notifications() {
  return (
    <GlassToaster
      side="bottom"
      align="end"
      title={strings.notifications}
      aria-label={strings.notifications}
      labels={{ less: strings.less, clear: strings.clear }}
    />
  );
}
