"""Çok biçimli doğruluk seti (F11.6): Word, PowerPoint, Excel ve taranmış PDF.

63'lük set yalnız iki metin PDF'i kapsıyor; uygulama ise F10'dan beri Word, PowerPoint, Excel ve
taranmış belge de okuyor. Bu betik o biçimler için dört **kurgusal** doküman üretir (kurumlar,
kişiler ve sayılar uydurmadır) ve sorularının kanıtlarını uygulamanın kendi okuma hattıyla
doğrular.

  build   Dört dokümanı eval/datasets/documents/ altına yazar. Aynı içerik her seferinde
          yeniden üretilebilir; dosyalar depoya da girer, ölçümler o dosyalarla yapılır.
  check   Dokümanları geçici bir kütüphaneye yükler ve test_seti_cok_bicim.csv'deki her
          kanıtın doğru dokümanın bir parçasında birebir geçtiğini denetler. Taranmış PDF'in
          kanıtı OCR çıktısıyla eşleşmek zorunda; eşleşmeyen kanıt burada yakalanır.

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.multiformat build
  backend\\.venv\\Scripts\\python -m eval.runners.multiformat check
"""

import argparse
import io
import sys
from collections.abc import Sequence
from pathlib import Path

from eval.common import DATASETS_DIR, DOCUMENTS_DIR, load_qa_set, temporary_library
from eval.metrics import normalize_spaces

SET_PATH = DATASETS_DIR / "test_seti_cok_bicim.csv"
WORD_NAME = "personel_yonetmeligi.docx"
SLIDES_NAME = "sulama_projesi.pptx"
SHEET_NAME = "satis_raporu.xlsx"
SCAN_NAME = "taranmis_genelge.pdf"
DOCUMENTS = (WORD_NAME, SLIDES_NAME, SHEET_NAME, SCAN_NAME)
FONT_PATH = Path("C:/Windows/Fonts/arial.ttf")  # Türkçe harfleri olan bir yazı tipi


# ---------------------------------------------------------------- Word
WORD_SECTIONS: list[tuple[str, list[str]]] = [
    (
        "Birinci Bölüm: Amaç ve Kapsam",
        [
            "Bu yönetmelik, Mavi Kule Yazılım A.Ş. çalışanlarının işe alım, çalışma düzeni, "
            "izin, yan haklar ve disiplin süreçlerini düzenler.",
            "Yönetmelik, belirli ve belirsiz süreli sözleşmeyle çalışan bütün personeli kapsar. "
            "Stajyerler yalnız çalışma düzeni ve disiplin hükümlerine tabidir.",
        ],
    ),
    (
        "İkinci Bölüm: İşe Alım",
        [
            "Açık pozisyonlar önce şirket içinde duyurulur ve iç duyuru en az beş iş günü "
            "yayında kalır.",
            "Yeni çalışanlar için deneme süresi iki aydır. Deneme süresi içinde taraflar "
            "sözleşmeyi bildirim süresine uymadan feshedebilir.",
            "İşe başlayan her çalışana ilk hafta içinde bir oryantasyon sorumlusu atanır.",
        ],
    ),
    (
        "Üçüncü Bölüm: Çalışma Düzeni",
        [
            "Haftalık çalışma süresi 45 saattir. Çekirdek çalışma saatleri 10.00 ile 16.00 "
            "arasıdır; çalışanlar bu saatlerde ulaşılabilir olmak zorundadır.",
            "Uzaktan çalışma haftada en fazla iki gün yapılabilir. Uzaktan çalışma talebi en "
            "az üç iş günü önce yöneticiye bildirilir.",
            "Fazla çalışma ücreti, normal saat ücretinin yüzde elli fazlasıyla ödenir. Bir "
            "çalışanın yıllık fazla çalışma süresi 270 saati geçemez.",
        ],
    ),
    (
        "Dördüncü Bölüm: İzinler",
        [
            "Yıllık ücretli izin süreleri kıdeme göre aşağıdaki tabloda gösterilmiştir.",
            "Babalık izni on iş günüdür. Evlenen çalışana beş gün ücretli izin verilir.",
            "Yıllık iznin en az on günü kesintisiz kullanılır; kalan kısım bölünebilir.",
        ],
    ),
    (
        "Beşinci Bölüm: Yan Haklar",
        [
            "Çalışanlara günlük 450 TL tutarında yemek kartı yüklemesi yapılır.",
            "Her çalışan için yıllık eğitim bütçesi kişi başı 12.000 TL olarak belirlenmiştir. "
            "Bütçe, yöneticinin onayıyla kurs, sertifika ve konferans giderlerinde kullanılır.",
            "Şirket, çalışanların özel sağlık sigortası priminin yüzde yetmişini karşılar.",
        ],
    ),
    (
        "Altıncı Bölüm: Disiplin",
        [
            "Disiplin kurulu beş üyeden oluşur ve insan kaynakları müdürü kurula başkanlık eder.",
            "Kurul, savunması alınmamış bir çalışan hakkında karar veremez. Çalışana savunma "
            "için en az üç iş günü süre tanınır.",
        ],
    ),
]
LEAVE_TABLE = [
    ["Kıdem", "Yıllık izin"],
    ["1 yıldan 5 yıla kadar", "14 gün"],
    ["5 yıldan 15 yıla kadar", "20 gün"],
    ["15 yıl ve üzeri", "26 gün"],
]


def build_word() -> bytes:
    from docx import Document

    document = Document()
    document.core_properties.author = "Değerlendirme seti"
    document.add_heading("Mavi Kule Yazılım A.Ş. Personel Yönetmeliği", level=0)
    for title, paragraphs in WORD_SECTIONS:
        document.add_heading(title, level=1)
        for text in paragraphs:
            document.add_paragraph(text)
            if text.startswith("Yıllık ücretli izin süreleri"):
                table = document.add_table(rows=len(LEAVE_TABLE), cols=2)
                for r, row in enumerate(LEAVE_TABLE):
                    for c, value in enumerate(row):
                        table.cell(r, c).text = value
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# ---------------------------------------------------------------- PowerPoint
SLIDES: list[tuple[str, list[str], str]] = [
    (
        "Damla: Akıllı Sulama Projesi",
        ["Toprak nemine göre çalışan sulama sistemi", "Proje sunumu, Ocak 2027"],
        "Proje ekibi altı kişiden oluşuyor: iki yazılımcı, iki ziraat mühendisi, bir "
        "elektronik mühendisi ve bir proje yöneticisi.",
    ),
    (
        "Sorun",
        [
            "Salma sulamada suyun yarıya yakını bitkiye ulaşmadan kayboluyor",
            "Çiftçi sulama zamanına gözle karar veriyor",
        ],
        "",
    ),
    (
        "Çözüm ve Hedefler",
        [
            "Tarlaya yerleştirilen nem sensörleri her 15 dakikada bir ölçüm gönderir",
            "Su tasarrufu hedefi yüzde 35",
            "Verim artışı hedefi yüzde 12",
        ],
        "",
    ),
    (
        "Pilot Uygulama",
        [
            "Pilot uygulama Ceyhan'da 40 dekarlık bir pamuk tarlasında yapılacak",
            "Proje süresi 18 ay",
        ],
        "Pilot tarlanın sahibi kooperatif üyesi bir çiftçi; sözleşme imzalandı.",
    ),
    ("Bütçe", [], ""),  # tablo eklenir
    ("Sensör Kurulum Planı", [], ""),  # grafik eklenir
    (
        "Riskler",
        [
            "Sensör pil ömrü üç yıl; değişim maliyeti işletme bütçesine eklenmeli",
            "Kırsalda mobil bağlantı zayıf olabilir; LoRa ağ geçidi kullanılacak",
        ],
        "",
    ),
]
BUDGET_TABLE = [
    ["Kalem", "Tutar"],
    ["Sensörler ve ağ geçidi", "960.000 TL"],
    ["Yazılım geliştirme", "840.000 TL"],
    ["Saha çalışması", "360.000 TL"],
    ["Toplam", "2.160.000 TL"],
]
SENSOR_PLAN = (("1. çeyrek", "2. çeyrek", "3. çeyrek", "4. çeyrek"), (20, 60, 120, 200))


def build_slides() -> bytes:
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches

    deck = Presentation()
    for number, (title, bullets, note) in enumerate(SLIDES, start=1):
        layout = deck.slide_layouts[0 if number == 1 else 5 if not bullets else 1]
        slide = deck.slides.add_slide(layout)
        slide.shapes.title.text = title
        if bullets:
            body = slide.placeholders[1].text_frame
            body.text = bullets[0]
            for line in bullets[1:]:
                body.add_paragraph().text = line
        if title == "Bütçe":
            rows, cols = len(BUDGET_TABLE), 2
            shape = slide.shapes.add_table(rows, cols, Inches(1), Inches(2), Inches(8), Inches(3))
            for r, row in enumerate(BUDGET_TABLE):
                for c, value in enumerate(row):
                    shape.table.cell(r, c).text = value
        if title == "Sensör Kurulum Planı":
            data = CategoryChartData()
            data.categories = SENSOR_PLAN[0]
            data.add_series("Kurulan sensör sayısı", SENSOR_PLAN[1])
            frame = slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(2), Inches(8), Inches(4.5), data
            )
            frame.chart.has_title = True
            frame.chart.chart_title.text_frame.text = "Çeyreklere göre sensör kurulumu"
        if note:
            slide.notes_slide.notes_text_frame.text = note
    buffer = io.BytesIO()
    deck.save(buffer)
    return buffer.getvalue()


# ---------------------------------------------------------------- Excel
MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran")
REGIONS = ("Adana", "İzmir", "Ankara")
PRODUCTS = {"Dizüstü": 31_000, "Tablet": 12_500}


def _units(month: int, region: int, product: int) -> int:
    """Kurgusal ama belirli (her koşuda aynı) adetler."""
    return 18 + (month * 7 + region * 11 + product * 5) % 29


def build_sheet() -> bytes:
    from openpyxl import Workbook

    workbook = Workbook()
    sales = workbook.active
    assert sales is not None
    sales.title = "Satışlar"
    sales.append(["Ay", "Bölge", "Ürün", "Adet", "Tutar (TL)"])
    for m, month in enumerate(MONTHS):
        for r, region in enumerate(REGIONS):
            for p, (product, price) in enumerate(PRODUCTS.items()):
                units = _units(m, r, p)
                sales.append([month, region, product, units, units * price])
    staff = workbook.create_sheet("Satış Ekibi")
    staff.append(["Bölge", "Bölge sorumlusu", "Ekip büyüklüğü", "Yıllık hedef (TL)"])
    staff.append(["Adana", "Selin Akbaş", 4, 9_000_000])
    staff.append(["İzmir", "Murat Kaya", 6, 12_500_000])
    staff.append(["Ankara", "Elif Durmaz", 5, 11_000_000])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


# ---------------------------------------------------------------- taranmış PDF
SCAN_PAGES = [
    [
        "GENELGE",
        "Sayı: 2027/04",
        "Konu: Yangın tatbikatı",
        "",
        "Yerleşkemizde yıllık yangın tatbikatı 18 Mart 2027",
        "Perşembe günü saat 14.30'da yapılacaktır.",
        "",
        "Alarm çaldığında bütün personel binayı en yakın",
        "çıkıştan terk eder ve B otoparkındaki toplanma",
        "alanına gider. Asansör kullanılmaz.",
        "",
        "Binanın tamamen boşaltılması için hedef süre",
        "dört dakikadır.",
        "",
        "Tatbikata katılım bütün personel için zorunludur.",
    ],
    [
        "Her katta bir kat sorumlusu görevlendirilmiştir.",
        "Kat sorumluları, katlarında kimsenin kalmadığını",
        "kontrol ederek tahliye listesini imzalar.",
        "",
        "Yangın söndürücüler altı ayda bir kontrol edilir.",
        "Son kontrol tarihi her söndürücünün etiketinde",
        "yazılıdır.",
        "",
        "Gerçek bir yangında önce 112 aranır.",
        "",
        "Tatbikat sonrası değerlendirme toplantısı",
        "20 Mart 2027 saat 10.00'da konferans salonunda yapılacaktır.",
        "",
        "İdari İşler Müdürlüğü",
    ],
]


def build_scan() -> bytes:
    """Metni A4 bir resme yazar, hafifçe döndürür ve resimden PDF yapar: metin katmanı yok,
    uygulama bu dosyayı ancak OCR ile okuyabilir."""
    from PIL import Image, ImageDraw, ImageFont

    width, height = 1654, 2339  # A4, 200 dpi
    font = ImageFont.truetype(str(FONT_PATH), 40)
    bold = ImageFont.truetype(str(FONT_PATH).replace("arial", "arialbd"), 46)
    images = []
    for index, lines in enumerate(SCAN_PAGES):
        page = Image.new("L", (width, height), 250)
        draw = ImageDraw.Draw(page)
        y = 200
        for line in lines:
            if line:
                draw.text((170, y), line, fill=25, font=bold if line == "GENELGE" else font)
            y += 66
        page = page.rotate(
            0.6 if index == 0 else -0.4, fillcolor=250, resample=Image.Resampling.BICUBIC
        )
        images.append(page.convert("RGB"))
    buffer = io.BytesIO()
    images[0].save(buffer, "PDF", resolution=200.0, save_all=True, append_images=images[1:])
    return buffer.getvalue()


BUILDERS = {
    WORD_NAME: build_word,
    SLIDES_NAME: build_slides,
    SHEET_NAME: build_sheet,
    SCAN_NAME: build_scan,
}


def build(_: argparse.Namespace) -> None:
    for name, builder in BUILDERS.items():
        data = builder()
        (DOCUMENTS_DIR / name).write_bytes(data)
        print(f"{name}: {len(data) / 1024:.0f} KB")


def check(_: argparse.Namespace) -> None:
    """Her kanıt doğru dokümanın en az bir parçasında birebir geçiyor mu?"""
    items = load_qa_set(SET_PATH)
    with temporary_library(documents=DOCUMENTS) as (service, _settings):
        chunks: dict[str, list[str]] = {}
        for info in service.documents.list():
            texts = [normalize_spaces(c.text) for c in service.get_chunks(info.id)]
            chunks[info.filename] = texts
    missing = 0
    for item in items:
        for evidence in item.evidences:
            needle = normalize_spaces(evidence)
            if not any(needle in text for text in chunks.get(item.document, [])):
                missing += 1
                print(f"  {item.no} ({item.document}) kanıt yok: {evidence!r}")
    answerable = sum(1 for i in items if i.category != "yok")
    print(f"{len(items)} soru ({answerable} cevaplı), {missing} eşleşmeyen kanıt")
    if missing:
        sys.exit(1)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Çok biçimli doğruluk seti (F11.6)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build").set_defaults(func=build)
    sub.add_parser("check").set_defaults(func=check)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
