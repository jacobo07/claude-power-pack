"""Query intelligence (contract s12): intent-specific query strategies, deterministic, with an id per strategy so yield can be measured.

A strategy is (intent, template id, language). `generate()` is pure; ordering of strategies for an intent follows the promotion
file written by the flywheel (yieldlab.py), so learned results change future queries. Nothing here calls the network.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMOTED = ROOT / "vault" / "programs" / "usie" / "flywheel" / "promoted.json"

# intent -> template id -> {lang: template}. {t} topic term, {place} optional geography.
INTENTS: dict[str, dict[str, dict[str, str]]] = {
    "problems": {"p1": {"en": "{t} problem", "es": "problema con {t}"}, "p2": {"en": "struggling with {t}", "es": "no consigo {t}"},
                 "p3": {"en": "{t} not working", "es": "{t} no funciona"}},
    "unmet_needs": {"n1": {"en": "wish there was {t}", "es": "ojalá existiera {t}"}, "n2": {"en": "looking for {t}", "es": "busco {t}"},
                    "n3": {"en": "is there a tool for {t}", "es": "alguna herramienta para {t}"}},
    "alternatives": {"a1": {"en": "alternative to {t}", "es": "alternativa a {t}"}, "a2": {"en": "instead of {t}", "es": "en vez de {t}"},
                     "a3": {"en": "{t} vs", "es": "{t} o"}},
    "frustrations": {"f1": {"en": "{t} frustrating", "es": "{t} frustrante"}, "f2": {"en": "hate {t}", "es": "odio {t}"},
                     "f3": {"en": "{t} annoying", "es": "{t} molesto"}},
    "purchase_barriers": {"b1": {"en": "{t} too expensive", "es": "{t} demasiado caro"}, "b2": {"en": "worth paying for {t}", "es": "merece la pena pagar {t}"},
                          "b3": {"en": "afraid to buy {t}", "es": "miedo a contratar {t}"}},
    "emerging": {"e1": {"en": "new way to {t}", "es": "nueva forma de {t}"}, "e2": {"en": "anyone tried {t}", "es": "alguien ha probado {t}"},
                 "e3": {"en": "{t} lately", "es": "{t} últimamente"}},
    "objections": {"o1": {"en": "why not {t}", "es": "por qué no {t}"}, "o2": {"en": "don't trust {t}", "es": "no me fío de {t}"},
                   "o3": {"en": "{t} scam", "es": "{t} estafa"}},
    "community_differences": {"c1": {"en": "how do you handle {t}", "es": "cómo gestionáis {t}"}, "c2": {"en": "what do you use for {t}", "es": "qué usáis para {t}"},
                              "c3": {"en": "{t} advice", "es": "consejo {t}"}},
    "competitors": {"k1": {"en": "{t} competitors", "es": "competidores de {t}"}, "k2": {"en": "switched from {t}", "es": "dejé {t}"},
                    "k3": {"en": "{t} review", "es": "opinión {t}"}},
    "product_gaps": {"g1": {"en": "{t} missing feature", "es": "{t} le falta"}, "g2": {"en": "{t} can't", "es": "{t} no puede"},
                     "g3": {"en": "{t} limitation", "es": "{t} limitación"}},
    "vocabulary": {"v1": {"en": "what is it called {t}", "es": "cómo se llama {t}"}, "v2": {"en": "{t} meaning", "es": "{t} significado"},
                   "v3": {"en": "{t} jargon", "es": "{t} jerga"}},
    "segments": {"s1": {"en": "{t} for freelancers", "es": "{t} para autónomos"}, "s2": {"en": "{t} for small business", "es": "{t} para pymes"},
                 "s3": {"en": "{t} for beginners", "es": "{t} para principiantes"}},
    "geography": {"y1": {"en": "{t} in {place}", "es": "{t} en {place}"}, "y2": {"en": "{t} {place} rules", "es": "{t} {place} normativa"},
                  "y3": {"en": "{t} {place} cost", "es": "{t} {place} precio"}},
    "conversational": {"q1": {"en": "how do I {t}", "es": "cómo puedo {t}"}, "q2": {"en": "can someone explain {t}", "es": "alguien me explica {t}"},
                       "q3": {"en": "what should I do about {t}", "es": "qué hago con {t}"}},
}

# Relevance cues are kept apart from the templates on purpose: a result is relevant when it speaks about the topic AND in the
# register of the intent, so a strategy cannot score by merely echoing its own query words back.
CUES: dict[str, tuple[str, ...]] = {
    "problems": ("problem", "issue", "struggl", "can't", "cannot", "broken", "error", "problema", "fallo"),
    "unmet_needs": ("wish", "looking for", "need", "tool", "software", "busco", "necesito", "herramienta"),
    "alternatives": ("alternative", "instead", "replace", "switch", "vs", "alternativa", "en vez"),
    "frustrations": ("frustrat", "hate", "annoy", "sick of", "tired of", "odio", "harto", "molest"),
    "purchase_barriers": ("expensive", "price", "cost", "afford", "worth", "caro", "precio", "merece"),
    "emerging": ("new", "trend", "started", "lately", "ai", "nuevo", "novedad"),
    "objections": ("trust", "scam", "risk", "why not", "doubt", "estafa", "fío", "riesgo"),
    "community_differences": ("how do you", "what do you use", "advice", "recommend", "cómo", "qué usáis", "consejo"),
    "competitors": ("competitor", "compare", "review", "switched", "versus", "competencia", "opinión"),
    "product_gaps": ("missing", "lacks", "limitation", "can't", "doesn't", "falta", "limitación"),
    "vocabulary": ("called", "term", "meaning", "jargon", "what is", "se llama", "significa"),
    "segments": ("freelanc", "small business", "beginner", "startup", "autónomo", "pyme"),
    "geography": ("in the us", "uk", "spain", "eu", "state", "country", "españa", "normativa"),
    "conversational": ("how do i", "how can i", "can someone", "what should", "cómo", "alguien"),
}


def strategies(intent: str) -> list[str]:
    if intent not in INTENTS:
        raise KeyError(f"unknown intent {intent!r}; known: {sorted(INTENTS)}")
    return list(INTENTS[intent])


def promoted() -> dict:
    try:
        return json.loads(PROMOTED.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ordered(intent: str, promo: dict | None = None) -> list[str]:
    """Strategy ids for an intent, promoted ones first (as the flywheel decided), the rest in declared order."""
    ids = strategies(intent)
    top = set((promo if promo is not None else promoted()).get(intent, []))
    return sorted(ids, key=lambda i: (i not in top, ids.index(i)))


def generate(intent: str, topic: str, *, lang: str = "en", place: str | None = None, promo: dict | None = None, limit: int | None = None) -> list[dict]:
    """[{strategy, intent, lang, query}] for one topic. geography requires a place; refusing beats inventing one."""
    if intent == "geography" and not place:
        raise ValueError("intent geography needs --place")
    out = []
    for sid in ordered(intent, promo):
        tpl = INTENTS[intent][sid].get(lang)
        if tpl is None:
            raise KeyError(f"no {lang!r} template for {intent}/{sid}")
        out.append({"strategy": sid, "intent": intent, "lang": lang, "query": tpl.format(t=topic, place=place or "").strip()})
    return out[:limit] if limit else out


def relevant(intent: str, topic_terms: list[str], text: str) -> bool:
    low = (text or "").lower()
    return any(t.lower() in low for t in topic_terms) and any(c in low for c in CUES[intent])
