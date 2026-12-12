import { GlassCard } from "../liquid-glass/glass-card";
import {
  RangeSlider,
  type RangeSliderProps,
} from "../liquid-glass/controls/RangeSlider";
import { useState, useEffect, type ComponentProps } from "react";
import { strings } from "@/lib/strings";

export function Surface(props: ComponentProps<typeof GlassCard>) {
  return <GlassCard material="tinted" {...props} />;
}

export function Temperature(
  props: Pick<RangeSliderProps, "value" | "onChange">,
) {
  const [glassAvailable, setGlassAvailable] = useState(false);
  useEffect(() => {
    let mounted = true;
    // Kontrolün kendi paylaşılan motoru kullanılır; deneme için ayrı bağlam açılmaz.
    void import("../liquid-glass/controls/glass/runtime")
      .then(({ getGlassRuntime }) => getGlassRuntime())
      .then(() => {
        if (mounted) setGlassAvailable(true);
      })
      .catch(() => {
        if (mounted) setGlassAvailable(false);
      });
    return () => {
      mounted = false;
    };
  }, []);
  const label =
    strings.temperature +
    " · " +
    (props.value ?? 0).toLocaleString("tr-TR", { minimumFractionDigits: 1 });
  if (!glassAvailable)
    return (
      <label className="temperature-native">
        {label}
        <input
          type="range"
          min={0}
          max={1}
          step={0.1}
          value={props.value}
          onChange={(e) => props.onChange?.(e.currentTarget.valueAsNumber)}
        />
      </label>
    );
  return (
    <RangeSlider
      min={0}
      max={1}
      step={0.1}
      color="#01692C"
      label={label}
      showValue={false}
      {...props}
    />
  );
}
