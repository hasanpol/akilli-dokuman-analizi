import { useState } from "react";
import { Surface, Temperature } from "@/components/ui/Glass";

export default function GlassShowcase() {
  const [temperature, setTemperature] = useState(0.3);
  return <main className="mx-auto max-w-2xl p-8">
    <h1>Cam bileşenleri</h1>
    <Surface className="my-4 p-6"><h2>Cam yüzey</h2></Surface>
    <Surface className="p-6"><Temperature value={temperature} onChange={setTemperature} /></Surface>
  </main>;
}
