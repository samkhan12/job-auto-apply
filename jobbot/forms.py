"""Generic form filler used by LinkedIn and Indeed application steps."""
from pathlib import Path

from .answers import find_answer, pick_option

DESCRIBE_JS = """el => {
  const text = n => n ? n.innerText.trim() : '';
  const byId = el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null;
  const label = text(byId) || text(el.closest('label')) || el.getAttribute('aria-label') || '';
  const group = el.closest('fieldset');
  const legend = group ? text(group.querySelector('legend')) : '';
  return {
    tag: el.tagName.toLowerCase(), type: (el.type || '').toLowerCase(),
    label, legend, name: el.name || '', value: el.value || '', checked: !!el.checked,
    required: !!(el.required || el.getAttribute('aria-required') === 'true'
      || (group && group.getAttribute('aria-required') === 'true')),
    options: el.tagName === 'SELECT' ? [...el.options].map(o => o.text.trim()) : [],
    selected: el.tagName === 'SELECT' ? el.selectedIndex : -1,
  };
}"""

PLACEHOLDERS = ("", "select an option", "select", "choose", "--")


def fill_form(container, bank, resume_path):
    """Fill empty fields. Returns the required questions that could not be answered."""
    missing, radios = [], {}
    fields = container.locator("input, select, textarea")
    for i in range(fields.count()):
        field = fields.nth(i)
        info = field.evaluate(DESCRIBE_JS)
        kind = info["type"]
        if kind in ("hidden", "submit", "button", "search"):
            continue
        if kind == "file":
            if resume_path and Path(resume_path).is_file():
                field.set_input_files(resume_path)
            elif info["required"]:
                missing.append("resume upload (check resume_path)")
            continue
        if kind == "radio":
            radios.setdefault(info["name"], []).append((field, info))
            continue
        if not field.is_visible() or not field.is_enabled():
            continue
        question = info["label"] or info["legend"] or info["name"]
        answer = find_answer(question, bank)
        if kind == "checkbox":
            # consent boxes are only ticked when the answer bank says yes
            if not info["checked"]:
                if answer and answer.lower() == "yes":
                    field.check()
                elif info["required"]:
                    missing.append(question)
        elif info["tag"] == "select":
            current = info["options"][info["selected"]].lower() if info["selected"] >= 0 else ""
            if current.rstrip(".…") not in PLACEHOLDERS:
                continue
            option = pick_option(answer, info["options"]) if answer else None
            if option:
                field.select_option(label=option)
            elif info["required"]:
                missing.append(question)
        elif not info["value"]:
            if answer:
                field.fill(answer)
            elif info["required"]:
                missing.append(question)

    for group in radios.values():
        if any(info["checked"] for _, info in group):
            continue
        question = group[0][1]["legend"] or group[0][1]["name"]
        answer = find_answer(question, bank)
        match = next((f for f, info in group
                      if answer and info["label"].lower() == answer.lower()), None)
        if match:
            match.check(force=True)  # sites often hide the native radio
        elif any(info["required"] for _, info in group):
            missing.append(question)
    return missing
