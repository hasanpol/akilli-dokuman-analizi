import { GlassCard } from "../liquid-glass/glass-card";
import {
  RangeSlider,
  type RangeSliderProps,
} from "../liquid-glass/controls/RangeSlider";
import type { ComponentProps } from "react";

export function Surface(props: ComponentProps<typeof GlassCard>) {
  return <GlassCard material="tinted" {...props} />;
}

export function Temperature(
  props: Pick<RangeSliderProps, "value" | "onChange">,
) {
  return (
    <RangeSlider
      min={0}
      max={1}
      step={0.1}
      color="#01692C"
      label="Yaratıcılık"
      {...props}
    />
  );
}
