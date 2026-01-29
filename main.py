import random
import time
from openai import OpenAI
import pyaudio
import wave
import tempfile
import os

# Инициализация клиента
# ВАЖНО: Никогда не публикуйте свой реальный API ключ в интернете.
# Я оставил его здесь, чтобы код заработал, но лучше спрятать его в переменные среды.
client = OpenAI(
    api_key="API_KEY",
    base_url="https://api.groq.com/openai/v1"
)

word_dict = {
    "кот": "cat", "собака": "dog", "дом": "house", "машина": "car",
    "дерево": "tree", "книга": "book", "вода": "water", "огонь": "fire",
    "земля": "earth", "воздух": "air", "солнце": "sun", "луна": "moon",
    "звезда": "star", "цветок": "flower", "птица": "bird", "рыба": "fish",
    "человек": "person", "женщина": "woman", "мужчина": "man", "ребенок": "child"
}


def record_audio_with_pyaudio(duration=5, sample_rate=44100, chunk_size=1024):
    """Записывает аудио с помощью pyaudio"""
    audio_format = pyaudio.paInt16
    channels = 1

    p = pyaudio.PyAudio()

    stream = p.open(format=audio_format,
                    channels=channels,
                    rate=sample_rate,
                    input=True,
                    frames_per_buffer=chunk_size)

    print("Слушаю... (говорите сейчас)")
    frames = []

    for i in range(0, int(sample_rate / chunk_size * duration)):
        try:
            data = stream.read(chunk_size, exception_on_overflow=False)  # Добавлено для стабильности
            frames.append(data)
        except IOError as e:
            print(f"Ошибка записи: {e}")

    print("Обрабатываю...")

    stream.stop_stream()
    stream.close()
    p.terminate()

    # Создаем временный файл безопасным способом (mkstemp вместо mktemp)
    fd, temp_filename = tempfile.mkstemp(suffix='.wav')
    os.close(fd)  # Закрываем дескриптор файла сразу, чтобы wave мог его открыть

    with wave.open(temp_filename, 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(p.get_sample_size(audio_format))
        wf.setframerate(sample_rate)
        wf.writeframes(b''.join(frames))

    return temp_filename


def recognize_speech():
    """Записывает и распознает речь с помощью Groq Whisper API."""
    temp_filename = None
    try:
        temp_filename = record_audio_with_pyaudio(duration=4)  # Чуть уменьшил время для динамичности

        with open(temp_filename, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="whisper-large-v3",
                file=audio_file,
                response_format="text",
                language="en"  # Ожидаем ответ на английском
            )

        return str(transcription).lower().strip()

    except Exception as e:
        print(f"Ошибка при работе с API: {e}")
        return None
    finally:
        # Всегда удаляем файл, даже если была ошибка
        if temp_filename and os.path.exists(temp_filename):
            os.remove(temp_filename)


def main():
    print("Добро пожаловать в игру 'Переводчик'!")
    print("Я назову слово на русском, скажите его перевод на английском.")
    print("Игра начинается через 3 секунды...")
    time.sleep(3)

    score = 0
    total_questions = 5  # Уменьшил до 5 для теста

    items = list(word_dict.items())
    random.shuffle(items)  # Перемешиваем список, чтобы слова не повторялись

    for i in range(total_questions):
        russian_word, english_translation = items[i]

        print(f"\nРаунд {i + 1}/{total_questions}")
        print(f"Переведите слово: ** {russian_word.upper()} **")

        user_answer = recognize_speech()

        if user_answer is None:
            print("Не удалось распознать речь.")
            continue

        # Удаляем лишние знаки препинания (точки), которые может добавить Whisper
        clean_user = user_answer.replace('.', '').replace(',', '').strip()

        print(f"Вы сказали: '{clean_user}'")

        # Сравнение
        target_words = english_translation.lower().split()  # На случай синонимов, но тут просто слово
        if clean_user in target_words or clean_user == english_translation:
            print("✅ Правильно!")
            score += 1
        else:
            print(f"❌ Неправильно. Ответ: {english_translation}")

    print("\n" + "=" * 40)
    print(f"Счет: {score}/{total_questions}")
    print("=" * 40)


# ИСПРАВЛЕННАЯ СТРОКА ЗАПУСКА
if __name__ == "__main__":
    main()