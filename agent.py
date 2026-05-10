import argparse
import json
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).parent
SESSION_MEMORY = ROOT / "memory" / "session_memory.json"
LONG_TERM_MEMORY = ROOT / "memory" / "long_term_memory.json"
REPORT_PATH = ROOT / "reports" / "module_04_report.md"


def now_iso():
    return datetime.now().replace(microsecond=0).isoformat()


def read_json(path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def add_session_note(text, important=False):
    memory = read_json(SESSION_MEMORY, {"session_started_at": now_iso(), "notes": []})
    memory["notes"].append(
        {
            "text": text,
            "important": important,
            "created_at": now_iso(),
        }
    )
    write_json(SESSION_MEMORY, memory)
    return memory["notes"][-1]


def promote_important_notes():
    session = read_json(SESSION_MEMORY, {"session_started_at": now_iso(), "notes": []})
    long_term = read_json(LONG_TERM_MEMORY, {"facts": [], "updated_at": None})

    existing = {fact["text"] for fact in long_term["facts"]}
    promoted = []
    remaining = []

    for note in session["notes"]:
        if note.get("important") and note["text"] not in existing:
            fact = {
                "text": note["text"],
                "source": "session_memory",
                "created_at": note["created_at"],
                "promoted_at": now_iso(),
            }
            long_term["facts"].append(fact)
            promoted.append(fact)
            existing.add(note["text"])
        else:
            remaining.append(note)

    session["notes"] = remaining
    long_term["updated_at"] = now_iso()
    write_json(SESSION_MEMORY, session)
    write_json(LONG_TERM_MEMORY, long_term)
    return promoted


def show_memory():
    return {
        "session": read_json(SESSION_MEMORY, {"session_started_at": now_iso(), "notes": []}),
        "long_term": read_json(LONG_TERM_MEMORY, {"facts": [], "updated_at": None}),
    }


def answer(question):
    memory = show_memory()
    long_term_facts = memory["long_term"]["facts"]
    session_notes = memory["session"]["notes"]

    add_session_note(f"User asked: {question}")

    lines = [
        "Учебный агент получил вопрос:",
        f"- {question}",
        "",
        "Контекст из долгосрочной памяти:",
    ]
    if long_term_facts:
        lines.extend(f"- {fact['text']}" for fact in long_term_facts)
    else:
        lines.append("- Пока пусто.")

    lines.extend(["", "Контекст текущей сессии:"])
    if session_notes:
        lines.extend(f"- {note['text']}" for note in session_notes[-5:])
    else:
        lines.append("- Пока пусто.")

    lines.extend(
        [
            "",
            "Ответ:",
            "Разбей задачу на маленькие шаги, зафиксируй важные факты как important,",
            "а затем перенеси их в долгосрочную память командой promote.",
        ]
    )
    return "\n".join(lines)


def create_report(repo_url="TODO", student_name="TODO"):
    report = f"""# Отчёт по домашней работе: Модуль 4

## Студент
Имя: {student_name}

## Проект
- Название проекта: Study Memory Agent
- Ссылка на публичный GitHub-репозиторий: {repo_url}

## Агент
- Что делает агент: помогает учиться, сохраняет заметки текущей сессии, переносит важные факты в долгосрочную память и показывает контекст при ответе.
- Как запустить агента: `python agent.py ask "Как мне учиться эффективнее?"`

## Память
- Где хранится память сессии: `memory/session_memory.json`
- Где хранится долгосрочная память: `memory/long_term_memory.json`
- Как данные переносятся из сессии в долгосрочную память: заметка добавляется с флагом `--important`, затем команда `python agent.py promote` переносит её в `long_term_memory.json`.

## Локальный скилл
- Название скилла: `study-coach`
- Что делает скилл: помогает агенту превращать учебную цель в короткий план занятий.
- Где находится файл скилла в проекте: `skills/study-coach/SKILL.md`

## GitHub
- Git инициализирован: да
- GitHub-плагин в Codex авторизован: частично
- Проект запушен в публичный репозиторий: частично

## Что получилось
- Создан учебный агент с двумя уровнями памяти.
- Реализован перенос важных заметок из сессионной памяти в долгосрочную.
- Добавлен локальный скилл и документация проекта.

## Что было сложно
- Разделить временные заметки и факты, которые стоит хранить долго.

## Вопросы преподавателю
- Нужно ли в следующих версиях подключать реальную LLM API-модель или достаточно локальной логики агента?
"""
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")
    return REPORT_PATH


def main():
    parser = argparse.ArgumentParser(description="Study Memory Agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ask_parser = subparsers.add_parser("ask", help="Ask the study agent a question")
    ask_parser.add_argument("question")

    note_parser = subparsers.add_parser("note", help="Add a note to session memory")
    note_parser.add_argument("text")
    note_parser.add_argument("--important", action="store_true")

    subparsers.add_parser("promote", help="Move important session notes to long-term memory")
    subparsers.add_parser("memory", help="Show current memory")

    report_parser = subparsers.add_parser("report", help="Create homework report")
    report_parser.add_argument("--repo-url", default="TODO")
    report_parser.add_argument("--student-name", default="TODO")

    args = parser.parse_args()

    if args.command == "ask":
        print(answer(args.question))
    elif args.command == "note":
        note = add_session_note(args.text, args.important)
        print(f"Saved session note: {note['text']}")
    elif args.command == "promote":
        promoted = promote_important_notes()
        print(f"Promoted notes: {len(promoted)}")
    elif args.command == "memory":
        print(json.dumps(show_memory(), ensure_ascii=False, indent=2))
    elif args.command == "report":
        path = create_report(args.repo_url, args.student_name)
        print(f"Report created: {path}")


if __name__ == "__main__":
    main()
