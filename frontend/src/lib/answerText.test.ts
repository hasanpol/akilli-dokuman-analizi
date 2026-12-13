import { describe, expect, it } from "vitest";
import { unwrapAnswer } from "./answerText";

describe("unwrapAnswer", () => {
  it("```markdown çitine sarılmış raporu açar", () => {
    const raw = "```markdown\n# **Rapor**\n\n## Özet\nMetin (s. 1)\n```";
    expect(unwrapAnswer(raw)).toBe("# **Rapor**\n\n## Özet\nMetin (s. 1)");
  });

  it("akış sürerken kapanış çiti yoksa da açılış çitini kaldırır", () => {
    expect(unwrapAnswer("```md\n## Özet\n- madde")).toBe("## Özet\n- madde");
  });

  it("dilsiz çit yalnız ilk satırdaysa ve içi Markdown ise sarmalayıcıdır", () => {
    expect(unwrapAnswer("```\n## Özet\nmetin\n```")).toBe("## Özet\nmetin");
    const code = "Örnek:\n\n```\nprint(1)\n```";
    expect(unwrapAnswer(code)).toBe(code);
  });

  it("sarmalayıcının içindeki gerçek kod bloğunu korur", () => {
    const raw = "```markdown\n## Kod\n```python\nx = 1\n```\nSon.\n```";
    expect(unwrapAnswer(raw)).toBe("## Kod\n```python\nx = 1\n```\nSon.");
  });

  it("baştaki metinden sonra gelen ```markdown bloğunu da açar", () => {
    expect(unwrapAnswer("İşte rapor:\n```markdown\n## Özet\n```")).toBe(
      "İşte rapor:\n## Özet",
    );
  });

  it("bütün satırlardaki ortak girintiyi siler", () => {
    expect(unwrapAnswer("    ## Özet\n    - a\n      - b")).toBe(
      "## Özet\n- a\n  - b",
    );
  });

  it("normal cevaba dokunmaz", () => {
    const normal = "İş kazası [1] şudur:\n\n- madde\n\n```js\na()\n```";
    expect(unwrapAnswer(normal)).toBe(normal);
  });
});
