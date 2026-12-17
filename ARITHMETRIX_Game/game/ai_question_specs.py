import random
from fractions import Fraction

from .questions import QuestionData


class InvalidQuestionSpec(ValueError):
    """Raised when an AI-generated math specification is unsafe or inconsistent."""


class QuestionSpecBuilder:
    """
    Converts a small structured specification into a verified math question.

    The AI suggests the question type and numbers. Python calculates the answer,
    constructs the options, and creates the explanation. This avoids trusting an
    AI-generated answer key.
    """

    @staticmethod
    def _integer(values, key, minimum=1, maximum=1000):
        value = values.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidQuestionSpec(f"'{key}' must be an integer.")
        if not minimum <= value <= maximum:
            raise InvalidQuestionSpec(f"'{key}' is outside the permitted range.")
        return value

    @staticmethod
    def _fraction_text(value):
        value = Fraction(value)
        if value.denominator == 1:
            return str(value.numerator)
        return f"{value.numerator}/{value.denominator}"

    @staticmethod
    def _numeric_options(correct, unit=""):
        correct = int(correct)
        deltas = [1, -1, 2, -2, 3, -3, 5, -5, 7, -7, 10, -10, 12, -12, 15, -15, 20, -20]
        distractors = []
        for delta in deltas:
            candidate = correct + delta
            if candidate >= 0 and candidate != correct and candidate not in distractors:
                distractors.append(candidate)
            if len(distractors) == 3:
                break

        extra = 1
        while len(distractors) < 3:
            candidate = correct + extra
            if candidate not in distractors and candidate != correct:
                distractors.append(candidate)
            extra += 1

        values = [correct] + distractors
        random.shuffle(values)
        if unit:
            return [f"{value} {unit}" for value in values]
        return [str(value) for value in values]

    @classmethod
    def _fraction_options(cls, correct):
        offsets = [
            Fraction(1, 2), Fraction(-1, 2),
            Fraction(1, 3), Fraction(-1, 3),
            Fraction(1, 4), Fraction(-1, 4),
            Fraction(1, 5), Fraction(-1, 5),
            Fraction(1, 6), Fraction(-1, 6),
            Fraction(1, 7), Fraction(-1, 7),
            Fraction(1, 8), Fraction(-1, 8),
            Fraction(1, 9), Fraction(-1, 9),
        ]
        distractors = []
        for offset in offsets:
            candidate = correct + offset
            if candidate >= 0 and candidate != correct and candidate not in distractors:
                distractors.append(candidate)
            if len(distractors) == 3:
                break

        extra = 1
        while len(distractors) < 3:
            candidate = correct + Fraction(extra, 11)
            if candidate != correct and candidate not in distractors:
                distractors.append(candidate)
            extra += 1

        values = [correct] + distractors
        random.shuffle(values)
        return [cls._fraction_text(value) for value in values]

    @classmethod
    def build(cls, category, difficulty, spec):
        category = str(category).strip().lower()
        difficulty = str(difficulty).strip().lower()
        if difficulty not in ("easy", "medium", "hard"):
            raise InvalidQuestionSpec("Unknown difficulty.")
        if not isinstance(spec, dict) or not isinstance(spec.get("values"), dict):
            raise InvalidQuestionSpec("The AI response must contain a values object.")

        kind = spec.get("kind")
        values = spec["values"]
        if not isinstance(kind, str):
            raise InvalidQuestionSpec("The question kind is missing.")

        if category == "arithmetic":
            return cls._build_arithmetic(difficulty, kind, values)
        if category == "fraction":
            return cls._build_fraction(difficulty, kind, values)
        if category == "geometry":
            return cls._build_geometry(difficulty, kind, values)
        raise InvalidQuestionSpec("Unknown question category.")

    @classmethod
    def _build_arithmetic(cls, difficulty, kind, values):
        allowed = {
            "easy": {"add", "subtract", "multiply", "divide"},
            "medium": {"add_multiply", "multiply_subtract", "divide_add"},
            "hard": {"brackets", "double_product", "divide_add"},
        }
        if kind not in allowed[difficulty]:
            raise InvalidQuestionSpec("Question kind does not match difficulty.")

        if kind in ("add", "subtract"):
            a = cls._integer(values, "a", 1, 150)
            b = cls._integer(values, "b", 1, 150)
            if kind == "subtract" and a < b:
                raise InvalidQuestionSpec("Subtraction must not produce a negative result.")
            answer = a + b if kind == "add" else a - b
            operator = "+" if kind == "add" else "−"
            prompt = f"{a} {operator} {b} = ?"
            explanation = f"{a} {operator} {b} = {answer}."

        elif kind == "multiply":
            a = cls._integer(values, "a", 2, 12)
            b = cls._integer(values, "b", 2, 12)
            answer = a * b
            prompt = f"{a} × {b} = ?"
            explanation = f"{a} × {b} = {answer}."

        elif kind == "divide":
            a = cls._integer(values, "a", 4, 180)
            b = cls._integer(values, "b", 2, 12)
            if a % b:
                raise InvalidQuestionSpec("Division must produce a whole number.")
            answer = a // b
            prompt = f"{a} ÷ {b} = ?"
            explanation = f"{a} ÷ {b} = {answer}."

        elif kind == "add_multiply":
            a = cls._integer(values, "a", 1, 40)
            b = cls._integer(values, "b", 2, 20)
            c = cls._integer(values, "c", 2, 12)
            answer = a + b * c
            prompt = f"{a} + {b} × {c} = ?"
            explanation = f"Kerjakan perkalian lebih dahulu: {b} × {c} = {b*c}, lalu {a} + {b*c} = {answer}."

        elif kind == "multiply_subtract":
            a = cls._integer(values, "a", 2, 20)
            b = cls._integer(values, "b", 2, 20)
            c = cls._integer(values, "c", 1, 100)
            if a * b < c:
                raise InvalidQuestionSpec("The result must not be negative.")
            answer = a * b - c
            prompt = f"{a} × {b} − {c} = ?"
            explanation = f"{a} × {b} = {a*b}, kemudian {a*b} − {c} = {answer}."

        elif kind == "divide_add":
            a = cls._integer(values, "a", 4, 400)
            b = cls._integer(values, "b", 2, 20)
            c = cls._integer(values, "c", 1, 60)
            if a % b:
                raise InvalidQuestionSpec("Division must produce a whole number.")
            answer = a // b + c
            prompt = f"{a} ÷ {b} + {c} = ?"
            explanation = f"{a} ÷ {b} = {a//b}, kemudian {a//b} + {c} = {answer}."

        elif kind == "brackets":
            a = cls._integer(values, "a", 2, 30)
            b = cls._integer(values, "b", 2, 30)
            c = cls._integer(values, "c", 2, 15)
            answer = (a + b) * c
            prompt = f"({a} + {b}) × {c} = ?"
            explanation = f"Kerjakan kurung: {a} + {b} = {a+b}, lalu {a+b} × {c} = {answer}."

        else:  # double_product
            a = cls._integer(values, "a", 2, 20)
            b = cls._integer(values, "b", 2, 20)
            c = cls._integer(values, "c", 2, 20)
            d = cls._integer(values, "d", 2, 20)
            answer = a * b + c * d
            prompt = f"{a} × {b} + {c} × {d} = ?"
            explanation = f"{a} × {b} = {a*b} dan {c} × {d} = {c*d}; jumlahnya {answer}."

        return QuestionData(
            prompt=prompt,
            options=cls._numeric_options(answer),
            answer=str(answer),
            category="ARITMETIKA",
            source="AI",
            explanation=explanation,
        )

    @classmethod
    def _build_fraction(cls, difficulty, kind, values):
        allowed = {
            "easy": {"add_same_denominator", "subtract_same_denominator"},
            "medium": {"add", "subtract"},
            "hard": {"multiply", "divide"},
        }
        if kind not in allowed[difficulty]:
            raise InvalidQuestionSpec("Fraction kind does not match difficulty.")

        if kind in ("add_same_denominator", "subtract_same_denominator"):
            denominator = cls._integer(values, "denominator", 2, 20)
            n1 = cls._integer(values, "n1", 1, denominator - 1)
            n2 = cls._integer(values, "n2", 1, denominator - 1)
            if kind == "subtract_same_denominator" and n1 < n2:
                raise InvalidQuestionSpec("Fraction subtraction must not be negative.")
            first = Fraction(n1, denominator)
            second = Fraction(n2, denominator)
            operation = "+" if kind == "add_same_denominator" else "−"
            answer = first + second if operation == "+" else first - second

        else:
            n1 = cls._integer(values, "n1", 1, 12)
            d1 = cls._integer(values, "d1", 2, 15)
            n2 = cls._integer(values, "n2", 1, 12)
            d2 = cls._integer(values, "d2", 2, 15)
            first = Fraction(n1, d1)
            second = Fraction(n2, d2)

            if kind == "add":
                operation, answer = "+", first + second
            elif kind == "subtract":
                if first < second:
                    first, second = second, first
                operation, answer = "−", first - second
            elif kind == "multiply":
                operation, answer = "×", first * second
            else:
                operation, answer = "÷", first / second

        prompt = (
            f"{cls._fraction_text(first)} {operation} "
            f"{cls._fraction_text(second)} = ?"
        )
        answer_text = cls._fraction_text(answer)
        explanation = (
            f"Hasil operasi {cls._fraction_text(first)} {operation} "
            f"{cls._fraction_text(second)} adalah {answer_text}."
        )
        return QuestionData(
            prompt=prompt,
            options=cls._fraction_options(answer),
            answer=answer_text,
            category="PECAHAN",
            source="AI",
            explanation=explanation,
        )

    @classmethod
    def _build_geometry(cls, difficulty, kind, values):
        allowed = {
            "easy": {"square_area", "square_perimeter"},
            "medium": {"rectangle_area", "rectangle_perimeter", "triangle_area"},
            "hard": {"circle_area", "circle_circumference"},
        }
        if kind not in allowed[difficulty]:
            raise InvalidQuestionSpec("Geometry kind does not match difficulty.")

        if kind in ("square_area", "square_perimeter"):
            side = cls._integer(values, "side", 2, 30)
            if kind == "square_area":
                answer, unit = side * side, "cm²"
                prompt = f"Luas persegi dengan sisi {side} cm = ?"
                explanation = f"Luas = sisi × sisi = {side} × {side} = {answer} cm²."
            else:
                answer, unit = 4 * side, "cm"
                prompt = f"Keliling persegi dengan sisi {side} cm = ?"
                explanation = f"Keliling = 4 × sisi = 4 × {side} = {answer} cm."

        elif kind in ("rectangle_area", "rectangle_perimeter"):
            length = cls._integer(values, "length", 3, 40)
            width = cls._integer(values, "width", 2, 30)
            if kind == "rectangle_area":
                answer, unit = length * width, "cm²"
                prompt = f"Luas persegi panjang dengan panjang {length} cm dan lebar {width} cm = ?"
                explanation = f"Luas = panjang × lebar = {length} × {width} = {answer} cm²."
            else:
                answer, unit = 2 * (length + width), "cm"
                prompt = f"Keliling persegi panjang dengan panjang {length} cm dan lebar {width} cm = ?"
                explanation = f"Keliling = 2 × (p + l) = 2 × ({length} + {width}) = {answer} cm."

        elif kind == "triangle_area":
            base = cls._integer(values, "base", 4, 40)
            height = cls._integer(values, "height", 3, 30)
            if (base * height) % 2:
                raise InvalidQuestionSpec("Triangle area must be a whole number.")
            answer, unit = (base * height) // 2, "cm²"
            prompt = f"Luas segitiga dengan alas {base} cm dan tinggi {height} cm = ?"
            explanation = f"Luas = ½ × alas × tinggi = ½ × {base} × {height} = {answer} cm²."

        else:
            radius = cls._integer(values, "radius", 7, 14)
            if radius not in (7, 14):
                raise InvalidQuestionSpec("For this question, radius must be 7 or 14.")
            if kind == "circle_area":
                answer, unit = int((22 * radius * radius) / 7), "cm²"
                prompt = f"Luas lingkaran berjari-jari {radius} cm (π = 22/7) = ?"
                explanation = f"Luas = π × r² = 22/7 × {radius} × {radius} = {answer} cm²."
            else:
                answer, unit = int((44 * radius) / 7), "cm"
                prompt = f"Keliling lingkaran berjari-jari {radius} cm (π = 22/7) = ?"
                explanation = f"Keliling = 2 × π × r = 2 × 22/7 × {radius} = {answer} cm."

        return QuestionData(
            prompt=prompt,
            options=cls._numeric_options(answer, unit),
            answer=f"{answer} {unit}",
            category="GEOMETRI",
            source="AI",
            explanation=explanation,
        )
