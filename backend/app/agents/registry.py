from pathlib import Path
import yaml


def discover():
    registry = {}
    for path in sorted(Path(__file__).with_name("skills").glob("*/SKILL.md")):
        with path.open(encoding="utf8") as stream:
            if next(stream).strip() != "---":
                raise ValueError(path)
            header = []
            for line in stream:
                if line.strip() == "---":
                    break
                header.append(line)
            else:
                raise ValueError(path)
        meta = yaml.safe_load("".join(header))
        tool = meta["metadata"]["tool"]
        if tool in registry or meta["name"] != path.parent.name:
            raise ValueError(path)
        registry[tool] = (meta["metadata"]["label"], meta["description"], path)
    return registry


SKILLS = discover()


def instructions(names):
    return "\n".join(label + "：" + path.read_text(encoding="utf8").split("---", 2)[2].strip()
                      for tool, (label, _, path) in SKILLS.items() if tool in names)
