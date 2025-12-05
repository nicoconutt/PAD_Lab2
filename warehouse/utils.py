# warehouse/utils.py

import json
import xml.etree.ElementTree as ET


def to_json(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def _dict_to_xml(tag: str, data: dict) -> ET.Element:
    root = ET.Element(tag)
    for k, v in data.items():
        child = ET.SubElement(root, k)
        child.text = str(v)
    return root


def _list_to_xml(tag: str, items: list[dict], item_tag: str) -> ET.Element:
    root = ET.Element(tag)
    for d in items:
        root.append(_dict_to_xml(item_tag, d))
    return root


def to_xml(obj, root_tag="response", item_tag="item") -> bytes:
    """
    Transformă dict/list într-un XML simplu.
    """
    if isinstance(obj, dict):
        root = _dict_to_xml(root_tag, obj)
    elif isinstance(obj, list):
        root = _list_to_xml(root_tag, obj, item_tag)
    else:
        root = ET.Element(root_tag)
        root.text = str(obj)

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
