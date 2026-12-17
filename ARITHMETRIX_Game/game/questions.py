
import random
import hashlib
import re
from dataclasses import dataclass
from fractions import Fraction


@dataclass
class QuestionData:
    prompt: str
    options: list
    answer: str
    category: str
    source: str = "OFFLINE"
    explanation: str = ""
    fingerprint: str = ""

    def __post_init__(self):
        if not self.fingerprint:
            normalized = re.sub(r"\s+", " ", f"{self.category}:{self.prompt}".strip().lower())
            self.fingerprint = hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class Question:
    """Abstract parent for the three math question categories."""

    def __init__(self, difficulty):
        self.difficulty = difficulty

    def generate(self):
        raise NotImplementedError("Question subclasses must implement generate().")

    @staticmethod
    def _numeric_options(correct, unit=""):
        correct = int(correct)
        candidates = set()
        deltas = [-12, -9, -6, -4, -2, -1, 1, 2, 4, 6, 9, 12, 15, 18]
        while len(candidates) < 3:
            value = max(0, correct + random.choice(deltas))
            if value != correct:
                candidates.add(value)
        values = [correct] + list(candidates)
        random.shuffle(values)
        if unit:
            return [f"{value} {unit}" for value in values]
        return [str(value) for value in values]

    @staticmethod
    def _fraction_text(value):
        value = Fraction(value)
        if value.denominator == 1:
            return str(value.numerator)
        return f"{value.numerator}/{value.denominator}"

    @classmethod
    def _fraction_options(cls, correct):
        offsets = [
            Fraction(1, 2), Fraction(-1, 2),
            Fraction(1, 3), Fraction(-1, 3),
            Fraction(1, 4), Fraction(-1, 4),
            Fraction(1, 5), Fraction(-1, 5),
            Fraction(1, 6), Fraction(-1, 6),
            Fraction(1, 8), Fraction(-1, 8),
        ]
        candidates = set()
        for offset in offsets:
            candidate = correct + offset
            if candidate >= 0 and candidate != correct:
                candidates.add(candidate)
        while len(candidates) < 3:
            candidate = correct + Fraction(random.randint(1, 9), random.randint(2, 10))
            if candidate != correct:
                candidates.add(candidate)
        distractors = random.sample(list(candidates), 3)
        values = [correct] + distractors
        random.shuffle(values)
        return [cls._fraction_text(v) for v in values]


class ArithmeticQuestion(Question):
    """Polymorphic implementation for addition, subtraction, multiplication, division."""

    def generate(self):
        level = self.difficulty.lower()

        if level == "easy":
            operation = random.choice(["+", "-", "×", "÷"])
            if operation == "+":
                a, b = random.randint(2, 25), random.randint(2, 25)
                answer = a + b
            elif operation == "-":
                a = random.randint(8, 35)
                b = random.randint(1, a)
                answer = a - b
            elif operation == "×":
                a, b = random.randint(2, 10), random.randint(2, 10)
                answer = a * b
            else:
                divisor = random.randint(2, 10)
                quotient = random.randint(2, 10)
                a, b = divisor * quotient, divisor
                answer = quotient
            prompt = f"{a} {operation} {b} = ?"

        elif level == "medium":
            kind = random.choice(["two_step", "multiply_subtract", "division_add"])
            if kind == "two_step":
                a, b, c = random.randint(3, 20), random.randint(2, 9), random.randint(2, 9)
                answer = a + b * c
                prompt = f"{a} + {b} × {c} = ?"
            elif kind == "multiply_subtract":
                a, b, c = random.randint(3, 12), random.randint(3, 12), random.randint(2, 20)
                answer = a * b - c
                prompt = f"{a} × {b} − {c} = ?"
            else:
                divisor = random.randint(2, 9)
                quotient = random.randint(4, 18)
                add = random.randint(2, 20)
                answer = quotient + add
                prompt = f"{divisor * quotient} ÷ {divisor} + {add} = ?"

        else:
            kind = random.choice(["brackets", "double_product", "mixed_division"])
            if kind == "brackets":
                a, b, c = random.randint(4, 18), random.randint(3, 15), random.randint(2, 9)
                answer = (a + b) * c
                prompt = f"({a} + {b}) × {c} = ?"
            elif kind == "double_product":
                a, b = random.randint(3, 12), random.randint(3, 12)
                c, d = random.randint(2, 10), random.randint(2, 10)
                answer = a * b + c * d
                prompt = f"{a} × {b} + {c} × {d} = ?"
            else:
                divisor = random.randint(3, 12)
                quotient = random.randint(5, 20)
                a, b = divisor * quotient, divisor
                c = random.randint(8, 35)
                answer = quotient + c
                prompt = f"{a} ÷ {b} + {c} = ?"

        return QuestionData(
            prompt=prompt,
            options=self._numeric_options(answer),
            answer=str(answer),
            category="ARITMETIKA",
        )


class FractionQuestion(Question):
    """Question generator for basic and more complex fraction operations."""

    def generate(self):
        level = self.difficulty.lower()

        if level == "easy":
            denominator = random.choice([2, 3, 4, 5, 8])
            a = Fraction(random.randint(1, denominator - 1), denominator)
            b = Fraction(random.randint(1, denominator - 1), denominator)
            operation = random.choice(["+", "−"])
            answer = a + b if operation == "+" else abs(a - b)
        elif level == "medium":
            a = Fraction(random.randint(1, 5), random.randint(2, 8))
            b = Fraction(random.randint(1, 5), random.randint(2, 8))
            operation = random.choice(["+", "−"])
            answer = a + b if operation == "+" else abs(a - b)
        else:
            a = Fraction(random.randint(1, 5), random.randint(2, 8))
            b = Fraction(random.randint(1, 5), random.randint(2, 8))
            operation = random.choice(["×", "÷"])
            answer = a * b if operation == "×" else a / b

        prompt = (
            f"{self._fraction_text(a)} {operation} "
            f"{self._fraction_text(b)} = ?"
        )
        answer_text = self._fraction_text(answer)
        return QuestionData(
            prompt=prompt,
            options=self._fraction_options(answer),
            answer=answer_text,
            category="PECAHAN",
        )


class GeometryQuestion(Question):
    """Question generator for plane shapes and simple measurements."""

    def generate(self):
        level = self.difficulty.lower()

        if level == "easy":
            side = random.randint(2, 12)
            ask_area = random.choice([True, False])
            if ask_area:
                value, unit = side * side, "cm²"
                prompt = f"Luas persegi dengan sisi {side} cm = ?"
            else:
                value, unit = 4 * side, "cm"
                prompt = f"Keliling persegi dengan sisi {side} cm = ?"

        elif level == "medium":
            shape = random.choice(["rectangle", "triangle"])
            if shape == "rectangle":
                length, width = random.randint(5, 18), random.randint(3, 12)
                if random.choice([True, False]):
                    value, unit = length * width, "cm²"
                    prompt = f"Luas persegi panjang {length} × {width} cm = ?"
                else:
                    value, unit = 2 * (length + width), "cm"
                    prompt = f"Keliling persegi panjang dengan p={length} cm dan l={width} cm = ?"
            else:
                base, height = random.randint(6, 20), random.randint(4, 16)
                value, unit = (base * height) // 2, "cm²"
                prompt = f"Luas segitiga dengan alas {base} cm dan tinggi {height} cm = ?"

        else:
            radius = random.choice([7, 14])
            if random.choice([True, False]):
                value, unit = int((22 * radius * radius) / 7), "cm²"
                prompt = f"Luas lingkaran berjari-jari {radius} cm (π=22/7) = ?"
            else:
                value, unit = int((44 * radius) / 7), "cm"
                prompt = f"Keliling lingkaran berjari-jari {radius} cm (π=22/7) = ?"

        return QuestionData(
            prompt=prompt,
            options=self._numeric_options(value, unit),
            answer=f"{value} {unit}",
            category="GEOMETRI",
        )


class QuestionFactory:
    """Chooses a question subclass at random and calls its polymorphic generate()."""

    QUESTION_TYPES = (
        ArithmeticQuestion,
        FractionQuestion,
        GeometryQuestion,
    )

    @classmethod
    def create_question(cls, difficulty):
        question_class = random.choice(cls.QUESTION_TYPES)
        return question_class(difficulty).generate()
