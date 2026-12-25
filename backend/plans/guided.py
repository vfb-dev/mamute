"""Respostas em português da entrevista guiada, sem chamadas a modelos."""

import re
import unicodedata


def invitation(name=""):
    greeting = f"Olá, {name}!" if name else "Olá!"
    return (
        f"{greeting} Eu sou Ayla. Vou fazer algumas perguntas "
        "para montar seu treino semanal e sugerir refeições para o seu dia. Podemos começar?"
    )


QUESTIONS = {
    "age": "Quantos anos você tem?",
    "weight": "Qual é o seu peso em quilos?",
    "height": "Quanto você mede? Pode falar em metros ou centímetros.",
    "injuries": "Tem alguma lesão, dor ou limitação que eu deva levar em conta?",
    "fitness_goal": "Qual é seu principal objetivo com o treino?",
    "workout_days": "Quantos dias por semana você consegue treinar?",
    "fitness_level": "Como você descreveria sua experiência com treinos?",
    "dietary_restrictions": "Tem alergias, restrições alimentares ou alimentos que prefere evitar?",
}

LABELS = {
    "age": "Idade",
    "weight": "Peso",
    "height": "Altura",
    "injuries": "Lesões",
    "fitness_goal": "Objetivo",
    "workout_days": "Dias de treino",
    "fitness_level": "Experiência",
    "dietary_restrictions": "Restrições alimentares",
}

EXAMPLES = {
    "age": "Informe a idade em anos, por exemplo, 31.",
    "weight": "Informe o peso em quilos, por exemplo, 72,5.",
    "height": "Informe a altura em metros ou centímetros, por exemplo, 1,75 ou 175.",
    "workout_days": "Escolha um número de 1 a 7.",
    "injuries": "Descreva as lesões ou limitações em até 300 caracteres ou responda “nenhuma”.",
    "fitness_goal": "Descreva seu objetivo em até 200 caracteres.",
    "fitness_level": "Descreva sua experiência em até 150 caracteres, por exemplo, iniciante.",
    "dietary_restrictions": "Descreva as restrições em até 300 caracteres ou responda “nenhuma”.",
}

SMALL = (
    "zero um dois tres quatro cinco seis sete oito nove dez onze doze treze "
    "catorze quinze dezesseis dezessete dezoito dezenove"
)
TENS = "vinte trinta quarenta cinquenta sessenta setenta oitenta noventa"
NUMBERS = {word: n for n, word in enumerate(SMALL.split())}
NUMBERS.update({word: n * 10 for n, word in enumerate(TENS.split(), 2)})
NUMBERS.update(uma=1, duas=2, quatorze=14, cem=100, cento=100, duzentos=200)


def normalize(text):
    text = unicodedata.normalize("NFD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r",(?= [a-z])", "", text)
    return " ".join(text.split()).rstrip(".,!? ")


CORRECTIONS = {normalize(label): field for field, label in LABELS.items()}
CORRECTIONS.update(dias="workout_days", nivel="fitness_level", restricoes="dietary_restrictions")


def correction(text):
    """Aceita tanto o botão “Peso” quanto uma resposta como “peso 73 kg”."""
    text = " ".join(text.split()).rstrip(".,!? ")
    key = normalize(text)
    for label in sorted(CORRECTIONS, key=len, reverse=True):
        if re.match(rf"^{label}\b", key):
            return CORRECTIONS[label], text[len(label):].lstrip(" :,")
    return None, ""


def integer(text):
    if text.isdecimal():
        return int(text)
    parts = text.split(" e ")
    values = [NUMBERS.get(word) for word in parts]
    if None in values or len(values) > 3:
        raise ValueError
    for a, b in zip(values, values[1:]):
        if not (a >= 100 and 0 < b < 100 or 20 <= a < 100 and 0 < b < 10):
            raise ValueError
    return sum(values)


def measurement(field, text):
    text = text.removeprefix("eu ")
    if field == "age":
        text = text.removeprefix("tenho ")
        return integer(re.sub(r" *anos?$", "", text))
    if field == "workout_days":
        text = re.sub(r"^(?:treino|posso treinar|consigo treinar|sao) ", "", text)
        return integer(re.sub(r" *(?:dias?|vezes|vez|x)?(?: (?:por|na) semana)?$", "", text))

    if field == "height":
        text = re.sub(r"^(?:tenho|meco|minha altura e) ", "", text)
        unit = re.search(r"(?<![a-z])(cm|centimetros?|m|metros?)(?: de altura)?$", text)
        cm = bool(unit and unit[1].startswith("c"))
        if unit:
            text = text[:unit.start()].strip()
        # “1m75”, “um metro e setenta e cinco” e “um e setenta e cinco”.
        pair = re.fullmatch(r"(1|2|um|dois)(?: *m(?:etros?)? *(?:e )?| e )(.+)", text)
        if pair:
            rest = integer(pair[2])
            if rest >= 100:
                raise ValueError
            return integer(pair[1]) * 100 + rest
    else:
        text = re.sub(r"^(?:peso|meu peso e|estou com|tenho) ", "", text)
        text = re.sub(r" *(?:kgs?|quilos?|quilogramas?)$", "", text)

    whole, sep, fraction = re.sub(r" *(?:[.,]|virgula|ponto) *", ".", text).partition(".")
    value = integer(whole)
    if sep:
        decimals = fraction if fraction.isdecimal() else str(integer(fraction))
        value = float(f"{value}.{decimals}")
    if field == "height" and not cm and (unit or value < 3):
        return round(value * 100, 2)
    return value


def answer_value(field, text):
    value = normalize(text)
    if not value or value in {"sim", "sim tenho", "tenho", "nao sei"}:
        raise ValueError
    if field in {"age", "weight", "height", "workout_days"}:
        return measurement(field, value)
    if field in {"injuries", "dietary_restrictions"} and value in {"nao", "nao tenho", "nenhuma"}:
        return "nenhuma"
    return text.strip()
