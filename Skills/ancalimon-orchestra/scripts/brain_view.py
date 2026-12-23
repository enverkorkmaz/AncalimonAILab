"""Beyin note-read JSON çıktısını salt okunur olarak gösterir."""

import argparse
import json
import re
import sys


PREVIEW_LIMIT = 12_000
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ACCESS = "Tam bölüm için --section N, tüm not için --full kullanın."


def read_note(stream):
    note = json.load(stream)
    if not isinstance(note, dict) or not {"source", "exists", "sha256", "content"} <= note.keys():
        raise ValueError("source, exists, sha256 ve content alanları gerekli.")
    if not isinstance(note["source"], str) or not note["source"].strip():
        raise ValueError("source boş olmayan bir metin olmalı.")
    if not isinstance(note["exists"], bool):
        raise ValueError("exists bir mantıksal değer olmalı.")
    if note["exists"] or note["sha256"] not in (None, ""):
        if not isinstance(note["sha256"], str) or not re.fullmatch(r"[0-9a-fA-F]{64}", note["sha256"]):
            raise ValueError("sha256 64 onaltılık karakter olmalı.")
    if note["exists"] or note["content"] is not None:
        if not isinstance(note["content"], str):
            raise ValueError("content bir metin olmalı.")
    return note


def markdown_sections(content):
    title = None
    sections = []
    start = None
    fence = None
    offset = 0
    for line in content.splitlines(keepends=True):
        line_text = line.rstrip("\r\n")
        marker = FENCE.match(line_text)
        if fence is not None:
            if (marker and marker[1][0] == fence[0]
                    and len(marker[1]) >= len(fence) and not marker[2].strip()):
                fence = None
        elif marker:
            fence = marker[1]
        else:
            heading = HEADING.match(line_text)
            if heading:
                level = len(heading[1])
                name = re.sub(r"[ \t]+#+[ \t]*$", "", heading[2]).strip()
                if level <= 2 and start is not None:
                    sections.append((section_name, content[start:offset]))
                    start = None
                if level == 1 and title is None:
                    title = name
                if level == 2:
                    start = offset
                    section_name = name
        offset += len(line)
    if start is not None:
        sections.append((section_name, content[start:]))
    return title, sections


def preview(note, title, sections, output):
    print(f"Kaynak: {note['source']}\nSHA-256: {note['sha256']}", file=output)
    print(f"Proje başlığı: {title or '(yok)'}", file=output)
    if len(note["content"]) > PREVIEW_LIMIT:
        print(f"Uyarı: Not önizleme sınırını ({PREVIEW_LIMIT} karakter) aşıyor.", file=output)
    if not sections:
        print("Uyarı: Notta ## bölüm başlığı bulunamadı. Metin gösterilmedi.", file=output)
        print("Tüm not için --full kullanın.", file=output)
        return
    print("Önizleme yalnız ilk ## bölümünü kapsar. Başlık dışı kararlar için --full.", file=output)
    print("Bölüm dizini:", file=output)
    remaining = PREVIEW_LIMIT
    for number, (name, _) in enumerate(sections, 1):
        remaining -= len(name) + len(str(number)) + 3
        if remaining < 0:
            print(f"Uyarı: {number}–{len(sections)} arası dizinde gösterilmedi. " + ACCESS,
                  file=output)
            break
        print(f"{number}. {name}", file=output)
    if not title:
        print("Uyarı: Markdown proje başlığı bulunamadı.", file=output)
    first = sections[0][1]
    if len(first) > PREVIEW_LIMIT:
        print("Uyarı: İlk bölüm büyük olduğu için önizlemede gösterilmedi.", file=output)
    else:
        print("\nİlk bölüm (tam):", file=output)
        output.write(first)
        if not first.endswith("\n"):
            print(file=output)
    if first != note["content"] or len(first) > PREVIEW_LIMIT:
        print(ACCESS, file=output)


class TurkishParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Hata: Geçersiz seçenek. --help ile kullanım bilgisine erişin.\n")


def main(argv=None, stdin=None, stdout=None, stderr=None):
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr
    parser = TurkishParser(add_help=False)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--section", type=int, metavar="N")
    modes.add_argument("--full", action="store_true")
    modes.add_argument("--help", "-h", action="store_true")
    args = parser.parse_args(argv)
    if args.help:
        print("Kullanım: brain_view.py [--section N | --full]\n"
              "stdin: Beyin note-read JSON çıktısı.\n"
              "Varsayılan: kaynak, özet dizin ve ilk bölüm.\n" + ACCESS, file=stdout)
        return 0
    try:
        note = read_note(stdin)
        if not note["exists"]:
            print(f"Hata: Not bulunamadı. Kaynak: {note['source']}", file=stderr)
            return 1
        if args.full:
            stdout.write(note["content"])
            return 0
        title, sections = markdown_sections(note["content"])
        if args.section is not None:
            if not 1 <= args.section <= len(sections):
                raise ValueError(f"Bölüm numarası geçersiz (bölüm sayısı: {len(sections)}). "
                                 "Dizin için seçeneksiz, tüm not için --full kullanın.")
            stdout.write(sections[args.section - 1][1])
        else:
            preview(note, title, sections, stdout)
        return 0
    except (json.JSONDecodeError, UnicodeError):
        print("Hata: Geçersiz JSON veya Unicode metni.", file=stderr)
        return 2
    except ValueError as error:
        print(f"Hata: {error}", file=stderr)
        return 2


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", newline="")
    sys.exit(main())
