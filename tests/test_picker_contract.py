"""Lovelace picker registry/stub contract tests (pure text, no browser).

Run: python -m unittest discover -s tests -v

Contracts (home-assistant/frontend, verified against dev source 2026-12):
- `window.customCards` registry `type` must be the UNPREFIXED tag name;
  hui-card-picker prepends `custom:` itself, so a prefixed registration
  double-prefixes and the picker slot spins forever.
- `getStubConfig()` must OMIT `type`; getCardStubConfig() starts from
  `{type: 'custom:<tag>'}` and spreads the stub over it, so a `type` key in
  the stub overwrites the prefixed base and the picked config fails
  validation ("Unknown type", Save disabled).
- Editor `config-changed` defaults are the write side and MUST keep the
  prefixed `custom:<tag>` type so saved YAML stays valid.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ARTIFACTS = [
    "ha-notification-center-card.js",
    "dist/ha-notification-center-card.js",
    "notification-chip-card.js",
]


class PickerContractTests(unittest.TestCase):
    def _text(self, name):
        return (ROOT / name).read_text(encoding="utf-8")

    def test_registry_types_are_unprefixed_and_match_defined_tags(self):
        for name in ARTIFACTS:
            text = self._text(name)
            pushes = re.findall(r"window\.customCards\.push\(\{(.*?)\}\);", text, re.S)
            self.assertTrue(pushes, f"{name}: no customCards.push found")
            for block in pushes:
                match = re.search(r'type:\s*"([^"]+)"', block)
                self.assertIsNotNone(match, f"{name}: registry entry without type")
                card_type = match.group(1)
                self.assertFalse(
                    card_type.startswith("custom:"),
                    f"{name}: registry type must be unprefixed, got {card_type}",
                )
                self.assertIn(
                    f'customElements.define("{card_type}"',
                    text,
                    f"{name}: registry type {card_type} has no matching define",
                )
                self.assertIn(
                    "preview: true",
                    block,
                    f"{name}: registry entry {card_type} must keep preview: true",
                )

    def test_dedup_guards_use_unprefixed_types(self):
        for name in ARTIFACTS:
            text = self._text(name)
            guards = re.findall(
                r'window\.customCards\.some\(\(card\) => card\.type === "([^"]+)"\)',
                text,
            )
            self.assertTrue(guards, f"{name}: no customCards dedup guard found")
            for value in guards:
                self.assertFalse(
                    value.startswith("custom:"),
                    f"{name}: dedup guard checks prefixed type {value}",
                )

    def test_stub_configs_omit_type_key(self):
        for name in ARTIFACTS:
            text = self._text(name)
            stubs = re.findall(
                r"static getStubConfig\(\) \{\s*return \{(.*?)\};\s*\}", text, re.S
            )
            self.assertTrue(stubs, f"{name}: no getStubConfig found")
            for body in stubs:
                self.assertNotRegex(
                    body,
                    r"\btype\s*:",
                    f"{name}: getStubConfig must omit the type key",
                )

    def test_editor_defaults_keep_prefixed_type(self):
        for name in ARTIFACTS:
            text = self._text(name)
            defaults = re.findall(r'this\._config = \{\s*type: "([^"]+)"', text)
            self.assertTrue(defaults, f"{name}: no editor config default found")
            for value in defaults:
                self.assertTrue(
                    value.startswith("custom:"),
                    f"{name}: editor default type must keep the custom: prefix, got {value}",
                )


if __name__ == "__main__":
    unittest.main()