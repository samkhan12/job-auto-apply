"""Screening answers come only from config.yaml, so nothing is ever invented."""
import re


def find_answer(question, bank):
    """Return the most specific matching answer, or None."""
    q = " ".join(question.lower().split())
    best, best_rank = None, (0, 0)
    # "experience in Java" must not be answered by a general "total experience" rule
    skill_question = re.search(r"experience (in|with|on)\b|years (of|in) (?!experience|total|work|overall)", q)
    for item in bank:
        words = [str(w).lower() for w in item.get("match", [])]
        answer = str(item.get("answer", "")).strip()
        if not words or not answer:
            continue
        if skill_question and "total" in words:
            continue
        if all(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", q) for w in words):
            rank = (len(words), sum(map(len, words)))
            if rank > best_rank:
                best, best_rank = answer, rank
    return best


def pick_option(answer, options):
    a = answer.strip().lower()
    for opt in options:
        if opt.strip().lower() == a:
            return opt
    return None
