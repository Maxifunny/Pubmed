import xml.etree.ElementTree as ET
from pathlib import Path

from pmc import xml_to_text, bioc_xml_to_text


def convert_xml(xml_contents):
    try:
        return  xml_to_text(xml_contents
        )
    except Exception as error:
        print(f" JATS failed: {error}"
        )
        print ("Trying with Bioc")
        return bioc_xml_to_text(
        xml_contents
    )
xml_files = list(
    Path("articles").glob("PMC*/article.xml")
)

print()
print(f"Found {len(xml_files)} XML files.")
print()
failed  = 0
rebuilt = 0



for xml_path in xml_files:

    print(f"Processing {xml_path}")

    xml_contents = xml_path.read_bytes()
    try:
        article_text = convert_xml(
            xml_contents
        )
    except Exception as error:
        print(
            f"  FAILED: {error}"
        )
        failed += 1
        continue
    txt_path = (
        xml_path.parent / "article.txt"
    )

    txt_path.write_text(
        article_text,
        encoding="utf-8"
    )

    print(
        f"  -> {len(article_text):,} characters"
    )
    rebuilt +=1

print()
print("Finished.")
print(f"Rebuilt: {rebuilt}")
print(f"Failed:  {failed}")