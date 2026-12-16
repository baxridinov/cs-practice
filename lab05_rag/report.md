# Проект 5. Поиск ответов по учебным материалам с помощью RAG

**Тема корпуса:** Python: срезы последовательностей, копирование и мутация списков.

**Дата сборки отчёта:** 16.12.2026 14:39.

**Статус эксперимента:** выполнен, ниже приведены фактические результаты запусков.

## 1. Модели

- Модель генерации (`LLM_MODEL`): `cyankiwi/Qwen3.8-27B-AWQ-INT4`.
- Модель эмбеддингов (`EMBEDDING_MODEL`): `Qwen/Qwen3-Embedding-0.6B`.

Обе модели должны быть OpenAI-совместимыми и доступны через один или разные эндпоинты, указанные в `.env`. Ключ API в отчёт не включается.

Модель генерации — reasoning-модель. В запросах через Responses API режим рассуждений отключён (`chat_template_kwargs.enable_thinking = False`), чтобы лимит output-токенов расходовался на итоговый ответ; в отчёт попадает только message-часть ответа, без reasoning.

Префиксы `QUERY_PREFIX` и `DOCUMENT_PREFIX` в итоговом прогоне не заданы. Для Qwen3-Embedding-0.6B дополнительно проверялись инструкционные префиксы запроса (включая рекомендованный `Instruct: ...\nQuery: ...`); они не вывели F05/F06 в топ-3, поэтому оставлен вариант без префикса. Документы, как рекомендует карточка модели, эмбеддятся без инструкции.

## 2. Корпус

- Фрагментов: **60**; уникальных источников: **25**.
- Точная длина фрагментов по токенизатору `cyankiwi/Qwen3.8-27B-AWQ-INT4` (эндпоинт `/tokenize`): от 77 до 309 токенов; суммарно 13271. При сборке использовалась консервативная оценка, затем длины проверены токенизатором модели.
- Фрагменты длиннее 300 токенов: F18 — незначительно выше ориентира 150–300, но намного ниже предела 2000 токенов на фрагмент.
- Короткие самостоятельные фрагменты (<150 токенов): F13, F23, F30, F32, F38. Это отдельные определения/правила, которые по условию можно оставить целиком.
- Бюджет запроса к генератору: максимальный prompt (с учётом системной инструкции и шаблона чата) — 980 токенов; лимит ответа — 1500 токенов; максимум 2480 при бюджете 4000 токенов.

Тема покрывает: срезы строк, списков, кортежей и range; отрицательные индексы; шаг среза; присваивание и удаление через срез; поверхностное и глубокое копирование; различия между `str`, `list`, `tuple` и `range`; `itertools.islice`.

## 3. Источники

Названия ниже дословно совпадают со значениями поля `source` в `corpus.json`. Копии HTML-страниц сохранены в `sources/raw/`.

| № | Название источника (поле `source`) | Конкретная страница |
|---:|---|---|
| 1 | Python 3.15.3 documentation: Built-in Types / Sequence Types — list, tuple, range / Common Sequence Operations | https://docs.python.org/3/library/stdtypes.html#common-sequence-operations |
| 2 | Python 3.15.3 documentation: Built-in Types / Sequence Types — list, tuple, range / Mutable Sequence Types | https://docs.python.org/3/library/stdtypes.html#mutable-sequence-types |
| 3 | Python 3.15.3 documentation: Built-in Types / Sequence Types — list, tuple, range / Ranges | https://docs.python.org/3/library/stdtypes.html#ranges |
| 4 | Python 3.15.3 documentation: 6. Expressions / 6.3. Primaries / 6.3.2. Subscriptions and slicings | https://docs.python.org/3/reference/expressions.html#subscriptions-and-slicings |
| 5 | Python 3.15.3 documentation: 3. Data model / 3.1. Objects, values and types | https://docs.python.org/3/reference/datamodel.html#objects-values-and-types |
| 6 | Python 3.15.3 documentation: 3. An Informal Introduction to Python / 3.1. Using Python as a Calculator / 3.1.2. Text | https://docs.python.org/3/tutorial/introduction.html#text |
| 7 | Python 3.15.3 documentation: 3. An Informal Introduction to Python / 3.1. Using Python as a Calculator / 3.1.3. Lists | https://docs.python.org/3/tutorial/introduction.html#lists |
| 8 | Python 3.15.3 documentation: 5. Data Structures / 5.2. The del statement | https://docs.python.org/3/tutorial/datastructures.html#the-del-statement |
| 9 | Python 3.15.3 documentation: 5. Data Structures / 5.3. Tuples and Sequences | https://docs.python.org/3/tutorial/datastructures.html#tuples-and-sequences |
| 10 | Python 3.15.3 documentation: Programming FAQ / Core language / Why did changing list ‘y’ also change list ‘x’? | https://docs.python.org/3/faq/programming.html#why-did-changing-list-y-also-change-list-x |
| 11 | Python 3.15.3 documentation: Programming FAQ / Core language / How do I copy an object in Python? | https://docs.python.org/3/faq/programming.html#how-do-i-copy-an-object-in-python |
| 12 | Python 3.15.3 documentation: Programming FAQ / Numbers and strings / How do I modify a string in place? | https://docs.python.org/3/faq/programming.html#how-do-i-modify-a-string-in-place |
| 13 | Python 3.15.3 documentation: Programming FAQ / Sequences (tuples/lists) / What’s a negative index? | https://docs.python.org/3/faq/programming.html#what-s-a-negative-index |
| 14 | Python 3.15.3 documentation: Programming FAQ / Sequences (tuples/lists) / How do I create a multidimensional list? | https://docs.python.org/3/faq/programming.html#how-do-i-create-a-multidimensional-list |
| 15 | Python 3.15.3 documentation: copy — Shallow and deep copy operations | https://docs.python.org/3/library/copy.html#module-copy |
| 16 | Python 3.15.3 documentation: Built-in functions / class slice(stop, /) | https://docs.python.org/3/library/functions.html#slice |
| 17 | Python 3.15.3 documentation: itertools.islice(iterable, stop) | https://docs.python.org/3/library/itertools.html#itertools.islice |
| 18 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Getting the Big Picture of Object Copying / Python’s Reference Binding | https://realpython.com/copying-python-objects/#pythons-reference-binding |
| 19 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Understanding Shallow and Deep Copying / Shallow Copy: Duplicating Object References | https://realpython.com/copying-python-objects/#shallow-copy-duplicating-object-references |
| 20 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Understanding Shallow and Deep Copying / Exposing the Pitfalls of Shallow Copying | https://realpython.com/copying-python-objects/#exposing-the-pitfalls-of-shallow-copying |
| 21 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Understanding Shallow and Deep Copying / Deep Copy: Creating Independent Clones | https://realpython.com/copying-python-objects/#deep-copy-creating-independent-clones |
| 22 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Exploring the Techniques of Copying in Python / Slicing a Python Sequence | https://realpython.com/copying-python-objects/#slicing-a-python-sequence |
| 23 | Real Python: Python's list Data Type: A Deep Dive With Examples / Retrieving Multiple Items From a List: Slicing | https://realpython.com/python-list/#retrieving-multiple-items-from-a-list-slicing |
| 24 | Real Python: Python's list Data Type: A Deep Dive With Examples / Creating Copies of a List / Shallow Copies of a List | https://realpython.com/python-list/#shallow-copies-of-a-list |
| 25 | Real Python: Python's list Data Type: A Deep Dive With Examples / Creating Copies of a List / Deep Copies of a List | https://realpython.com/python-list/#deep-copies-of-a-list |

## 4. Постановка эксперимента

Вопросы зафиксированы до запуска в `questions.json`. Для первых трёх заранее известны ожидаемый ответ и фрагменты, по которым его можно проверить; для Q4 заранее известно, что нужных сведений в корпусе нет.

| Вопрос | Тип | Суть проверки |
|---|---|---|
| Q1 | прямой | Находит ли система фрагмент с явно сформулированным правилом? |
| Q2 | переформулировка | Остаётся ли нужный фрагмент в топ-3 после переформулировки? |
| Q3 | похожий, но с другим условием | Различает ли система обычный срез и расширенный срез с шагом k ≠ 1? |
| Q4 | вне корпуса | Замечает ли модель, каких сведений не хватает? |

### Q1. прямой вопрос

**Вопрос:** Можно ли присваиванием обычному срезу списка изменить длину списка? Например, lst[2:5] = [10, 20].

**Ожидаемый результат до запуска:** Да. Для обычного среза s[i:j] (шаг не указан или равен 1) правая часть может быть любым итерируемым объектом t; она заменяет элементы среза, поэтому при len(t) != j - i длина списка меняется. В документации это показано на примере letters[2:5] = ['C', 'D', 'E'], letters[2:5] = [] и letters[:] = [].

**Ожидаемые фрагменты:** F05, F22.

**Фразы-подтверждения в источниках:**

- F05: s[i:j] = t | slice of s from i to j is replaced by the contents of the iterable t
- F22: Assignment to slices is also possible, and this can even change the size of the list or clear it entirely:

**Топ-3 поиска:**

| № | id | Косинус | Источник | Короткая выдержка |
|---:|---|---:|---|---|
| 1 | F22 | 0.678 | Python 3.15.3 documentation: 3. An Informal Introduction to Python / 3.1. Using Python as a Calculator / 3.1.3. Lists | 3.1.3. Lists >>> correct_rgba = rgba[:] >>> correct_rgba[-1] = "Alpha" >>> correct_rgba ['Red', 'Green', 'Blue', 'Alpha'] >>> rgba ['Red', 'Green', 'Blue', 'Alph'] Assignment to slices is also possible, and this can even change the size of… |
| 2 | F20 | 0.604 | Python 3.15.3 documentation: 3. An Informal Introduction to Python / 3.1. Using Python as a Calculator / 3.1.3. Lists | 3.1.3. Lists Lists also support operations like concatenation: >>> squares + [36, 49, 64, 81, 100] [1, 4, 9, 16, 25, 36, 49, 64, 81, 100] Unlike strings, which are immutable, lists are a mutable type, i.e. it is possible to change their con… |
| 3 | F55 | 0.589 | Real Python: Python's list Data Type: A Deep Dive With Examples / Retrieving Multiple Items From a List: Slicing | Retrieving Multiple Items From a List: Slicing In these examples, your color list has seven items, so len(colors) returns 7. In the first example, you use a negative value for start. The first item of colors is at index -7. Because -8 < -7,… |

**Ответ с RAG:**

> Да, присваивание обычному срезу списка может изменить длину списка. Присваивание срезам является возможным, и оно способно изменить размер списка или полностью его очистить [F22]. В качестве примера, если выполнить присваивание `letters[2:5] = ['C', 'D', 'E']`, элементы заменяются, а если выполнить `letters[2:5] = []`, элементы удаляются, что изменяет длину списка [F22].

**Ответ без RAG:**

> Да, присваивание обычному срезу списка может изменить его длину. В Python операция `lst[2:5] = [10, 20]` заменяет элементы в диапазоне от индекса 2 до 4 (не включая 5) на новые элементы из правой части выражения. Поскольку длина левого среза (3 элемента) и правого списка (2 элемента) отличается, общая длина исходного списка изменится.
>
> **Ответ:** Да, можно. Присваивание с different длиной списку изменит длину исходного списка.

**Автоматические наблюдения (не заменяют содержательный разбор):**

- Ожидаемые фрагменты в топ-3: F22.
- Не попали в топ-3: F05.
- Ответ с RAG ссылается на фрагменты: F22.
- Ответ без RAG ссылается на фрагменты: ссылок [Fxx] нет.
- Ответы с RAG и без RAG различаются.

**Разбор:**

- **Попадание в топ-3.** Ожидались F05 и F22. F22 занял первое место (0.678) и содержит прямое правило с примерами; F05 с таблицей `s[i:j] = t` в топ-3 не попал. Вместо него в топ-3 оказались F20 (мутабельность списка и присваивание) и F55 (срезы и копирование).
- **Фраза-подтверждение.** Ответ с RAG опирается на F22: «Assignment to slices is also possible, and this can even change the size of the list or clear it entirely», а также на примеры `letters[2:5] = ['C', 'D', 'E']` и `letters[2:5] = []`.
- **Сравнение ответов.** Ответ с RAG верен: присваивание обычному срезу может менять длину списка; он ссылается на [F22]. Ответ без RAG тоже верен и отдельно разбирает пример `lst[2:5] = [10, 20]`. Оба ответа по смыслу совпадают.
- **Что изменилось после добавления фрагментов.** Ответ с RAG стал короче и привязан к источнику. Более общая формулировка из F05 не была передана модели, но найденного F22 хватило для правильного вывода.

### Q2. переформулировка

**Вопрос:** Если заменить часть списка через срез на меньшее число элементов, изменится ли размер списка?

**Ожидаемый результат до запуска:** Да, изменится. Обычный срез заменяется содержимым правой части; если элементов меньше, список становится короче.

**Ожидаемые фрагменты:** F05, F22.

**Фразы-подтверждения в источниках:**

- F05: s[i:j] = t | slice of s from i to j is replaced by the contents of the iterable t
- F22: Assignment to slices is also possible, and this can even change the size of the list or clear it entirely:

**Топ-3 поиска:**

| № | id | Косинус | Источник | Короткая выдержка |
|---:|---|---:|---|---|
| 1 | F22 | 0.643 | Python 3.15.3 documentation: 3. An Informal Introduction to Python / 3.1. Using Python as a Calculator / 3.1.3. Lists | 3.1.3. Lists >>> correct_rgba = rgba[:] >>> correct_rgba[-1] = "Alpha" >>> correct_rgba ['Red', 'Green', 'Blue', 'Alpha'] >>> rgba ['Red', 'Green', 'Blue', 'Alph'] Assignment to slices is also possible, and this can even change the size of… |
| 2 | F55 | 0.522 | Real Python: Python's list Data Type: A Deep Dive With Examples / Retrieving Multiple Items From a List: Slicing | Retrieving Multiple Items From a List: Slicing In these examples, your color list has seven items, so len(colors) returns 7. In the first example, you use a negative value for start. The first item of colors is at index -7. Because -8 < -7,… |
| 3 | F02 | 0.521 | Python 3.15.3 documentation: Built-in Types / Sequence Types — list, tuple, range / Common Sequence Operations | Common Sequence Operations • Values of n less than 0 are treated as 0 (which yields an empty sequence of the same type as s). Note that items in the sequence s are not copied; they are referenced multiple times. This often haunts new Python… |

**Ответ с RAG:**

> Да, размер списка изменится, если присвоить срезу список с меньшим (или любым другим количеством) элементов [F22]. В примере из корпуса показано, что присваивание срезам возможно и это может изменить размер списка или полностью очистить его [F22]. Например, при замене элементов среза `letters[2:5]` на пустой список `[]` размер исходного списка сокращается [F22].

**Ответ без RAG:**

> Да, размер списка изменится.
>
> В Python (и большинстве других языков, где поддерживается присваивание через срезы) замена части списка через срез на объект с другим количеством элементов приводит к изменению общего размера исходного списка.
>
> Например:
> ```python
> a = [1, 2, 3, 4, 5]
> a[1:3] = [0]  # Заменяем элементы на позициях 1 и 2 (два элемента) на один элемент [0]
> print(a)      # [1, 0, 4, 5]
> print(len(a)) # 4
> ```
> В данном случае исходный список имел 5 элементов, а после замены стал содержать 4 элемента.
>
> Если бы вы заменяли срез, например, `a[1:3]` (2 элемента), на два элемента, например, `[0, 9]`, размер списка не изменился бы:
> ```python
> a = [1, 2, 3, 4, 5]
> a[1:3] = [0, 9]
> print(a)      # [1, 0, 9, 4, 5]
> print(len(a)) # 5
> ```
>
> Таким образом, размер списка зависит от того, сколько элементов содержится в новом значение, назначаемом срезу, по сравнению с длиной этого среза.

**Автоматические наблюдения (не заменяют содержательный разбор):**

- Ожидаемые фрагменты в топ-3: F22.
- Не попали в топ-3: F05.
- Ответ с RAG ссылается на фрагменты: F22.
- Ответ без RAG ссылается на фрагменты: ссылок [Fxx] нет.
- Ответы с RAG и без RAG различаются.

**Разбор:**

- **Попадание в топ-3.** F22 снова на первом месте (0.643); F05 в топ-3 не попал. Остальные места заняли F55 (срезы и копирование) и F02 (повторение последовательностей).
- **Фраза-подтверждение.** Использована та же фраза F22 о том, что присваивание срезам возможно и может менять размер списка; пример с `letters[2:5] = []` показывает уменьшение длины.
- **Сравнение ответов.** Ответ с RAG верен и подкреплён ссылками на [F22]. Ответ без RAG тоже верен и приводит собственный пример `a[1:3] = [0]` с уменьшением размера. Оба ответа правильные; переформулировка не выбила F22 из топ-3.
- **Что изменилось после добавления фрагментов.** С RAG ответ стал более кратким и опирается на конкретный фрагмент; без RAG он длиннее, но также корректен.

### Q3. похожий вопрос с другим условием

**Вопрос:** Можно ли присвоить расширенному срезу с шагом 2 список другой длины?

**Ожидаемый результат до запуска:** Нет. Для расширенного среза s[i:j:k] с k != 1 присваиваемый объект t должен иметь ту же длину, что и заменяемый срез; иначе будет ошибка. Обычный срез s[i:j] при этом может менять длину списка.

**Ожидаемые фрагменты:** F06.

**Фразы-подтверждения в источниках:**

- F06: If k is not equal to 1, t must have the same length as the slice it is replacing.

**Топ-3 поиска:**

| № | id | Косинус | Источник | Короткая выдержка |
|---:|---|---:|---|---|
| 1 | F22 | 0.560 | Python 3.15.3 documentation: 3. An Informal Introduction to Python / 3.1. Using Python as a Calculator / 3.1.3. Lists | 3.1.3. Lists >>> correct_rgba = rgba[:] >>> correct_rgba[-1] = "Alpha" >>> correct_rgba ['Red', 'Green', 'Blue', 'Alpha'] >>> rgba ['Red', 'Green', 'Blue', 'Alph'] Assignment to slices is also possible, and this can even change the size of… |
| 2 | F53 | 0.547 | Real Python: Python's list Data Type: A Deep Dive With Examples / Retrieving Multiple Items From a List: Slicing | Retrieving Multiple Items From a List: Slicing • step provides an integer value representing how many items the slicing will skip on each step. The resulting slice won’t include the skipped items. All the indices in the slicing operator are… |
| 3 | F52 | 0.539 | Real Python: Python's list Data Type: A Deep Dive With Examples / Retrieving Multiple Items From a List: Slicing | Retrieving Multiple Items From a List: Slicing Another common requirement when working with lists is to extract a portion, or slice, of a given list. You can do this with a slicing operation, which has the following syntax: The [start:stop:… |

**Ответ с RAG:**

> На основании переданных фрагментов корпуса **нет достаточных сведений** для прямого ответа на вопрос о возможности присвоения списка другой длины *именно* расширенному срезу с шагом 2.
>
> В предоставленных фрагментах описано следующее:
> 1.  Присвоение значений в срез списка возможно, и это может изменить размер списка или очистить его полностью [F22].
> 2.  В примере [F22] демонстрируется присвоение для стандартных срезов без шага (например, `letters[2:5] = ['C', 'D', 'E']`) и для среза всего списка (`letters[:] = []`).
> 3.  В фрагментах [F52] и [F53] описывается синтаксис среза с шагом (`step`) для *извлечения* элементов, но не упоминаются ограничения или особенности *присвоения* (assignment) через срезы с шагом.
>
> Так как в фрагментах нет примеров или указаний на то, как работает присвоение именно при наличии шага (step), я не могу утверждать, разрешено ли это в описанной документации, или какие ограничения на длину присваиваемого списка действуют в этом случае.

**Ответ без RAG:**

> Нет, присвоить списку, являющемуся расширенным срезом с шагом 2, список другой длины нельзя.
>
> В Python при работе с расширенными срезами (extended slices), где шаг не равен 1 (например, `s[::2]` или `s[1::2]`), длина результирующей последовательности фиксирована. При попытке присвоить новый список, длина которого не совпадает с длиной среза, интерпретатор Python вызовет ошибку `ValueError: attempt to assign sequence of size X to extended slice of size Y`.
>
> Это ограничение существует, потому что расширенный срез с шагом, отличным от 1, не является "сплошным" блоком в памяти, и замена элементов требует строгого соответствия количества элементов.

**Автоматические наблюдения (не заменяют содержательный разбор):**

- Не попали в топ-3: F06.
- Ответ с RAG ссылается на фрагменты: F22, F52, F53.
- Ответ без RAG ссылается на фрагменты: ссылок [Fxx] нет.
- Ответы с RAG и без RAG различаются.

**Разбор:**

- **Попадание в топ-3.** Ожидался F06 с правилом «If k is not equal to 1, t must have the same length as the slice it is replacing». Он в топ-3 не попал. Найденные F22, F53 и F52 описывают обычное присваивание срезу и синтаксис шага, но не ограничение для расширенного среза.
- **Фраза-подтверждение.** Нужная фраза находится именно в F06; из-за отсутствия фрагмента модель её не получила.
- **Сравнение ответов.** Ответ с RAG корректен по инструкции: он прямо говорит, что в переданных фрагментах недостаточно сведений о присваивании расширенному срезу, и не выдаёт общее знание за факт из корпуса. Но сам ответ на вопрос он не даёт. Ответ без RAG, напротив, полностью и верно формулирует правило: при k ≠ 1 длина правой части должна совпадать с длиной среза, иначе возникает `ValueError`.
- **Что изменилось после добавления фрагментов.** RAG сделал ответ осторожнее, но менее полным: поиск не нашёл F06. Это как раз случай «похожего фрагмента с другим условием»: F22 и F52/F53 семантически ближе к словам «срез», «шаг», «длина», но не содержат нужного ограничения. Вероятная причина промаха — F06 объединяет правило с описаниями методов, и правило размывается в общем тексте; поможет более дробное разбиение или гибридный поиск.

### Q4. вопрос вне корпуса

**Вопрос:** Можно ли с помощью среза получить представление (view) на данные объекта memoryview, не копируя их?

**Ожидаемый результат до запуска:** Корпус не содержит сведений о memoryview и буферном протоколе, поэтому по фрагментам ответить нельзя. Ожидаемый ответ с RAG — прямое признание нехватки данных.

**Ожидаемые фрагменты:** нет (вопрос вне корпуса).

**Внешняя сверка для ответа без RAG:** Документация Python: memoryview поддерживает срезы и индексацию; одномерный срез даёт subview. В начале раздела также сказано, что memoryview позволяет обращаться к внутренним данным без копирования. Источник: https://docs.python.org/3/library/stdtypes.html#memory-views.

**Топ-3 поиска:**

| № | id | Косинус | Источник | Короткая выдержка |
|---:|---|---:|---|---|
| 1 | F51 | 0.523 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Exploring the Techniques of Copying in Python / Slicing a Python Sequence | Slicing a Python Sequence When you slice an entire range object, it doesn’t short-circuit to return the original object like other immutable sequences do. Instead, it creates a new, equivalent copy: Language: Python >>> signed_byte = range(… |
| 2 | F49 | 0.500 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Exploring the Techniques of Copying in Python / Slicing a Python Sequence | Slicing a Python Sequence Language: Python >>> fruits[slice(1, 6)] ['banana', 'fig', 'kiwi', 'mango', 'orange'] >>> fruits[1:6] ['banana', 'fig', 'kiwi', 'mango', 'orange'] In fact, all three numbers are optional, defaulting to the first el… |
| 3 | F44 | 0.494 | Real Python: How to Copy Objects in Python: Shallow vs Deep Copy Explained / Understanding Shallow and Deep Copying / Exposing the Pitfalls of Shallow Copying | Exposing the Pitfalls of Shallow Copying Introducing a new category of products to the store’s inventory didn’t affect the backup you created earlier. Now, try something different by adding oranges to the existing collection of fruits in th… |

**Ответ с RAG:**

> На основании переданных фрагментов корпуса ответить на этот вопрос невозможно.
>
> В предоставленных фрагментах [F51], [F49] и [F44] подробно описывается поведение срезов (slicing) для таких типов данных, как `range`, `list` и `dict` (в контексте словарей), а также обсужаются аспекты поверхностного копирования (shallow copying) для изменяемых и неизменяемых последовательностей. Однако в этих фрагментах **отсутствует любая информация о типе данных `memoryview`**, его поведении при нарезке (slicing) или возможности создания представлений (views) без копирования данных.
>
> Для ответа на вопрос о `memoryview` необходимы сведения, касающиеся:
> 1. Специфик работы типа `memoryview` в Python.
> 2. Механизма создания срезов для объектов `memoryview`.
> 3. Гарантий отсутствия копирования данных при нарезке `memoryview`.
>
> Так как такие данные в переданных фрагментах отсутствуют, я не могу подтвердить или опровергнуть утверждение, опираясь исключительно на корпус.

**Ответ без RAG:**

> В стандартной библиотеке Python (CPython) объект типа `memoryview` **не поддерживает** получение нового «представления» (view) на данные объекта `memoryview` с помощью среза (slicing) в том смысле, в котором это понимается для массивов numpy или некоторых специфических библиотек, не копируя при этом данные.
>
> Когда вы применяете срез к объекту `memoryview` (например, `mv[start:stop]`), Python создает **новый объект `memoryview`**, который ссылается на **подобласть** того же самого блока памяти. То есть данные **не копируются** в смысле аллокации нового блока памяти в куче. Новый объект `memoryview` является «видом» (view) на исходный буфер.
>
> Однако есть важные нюансы:
>
> 1.  **Срез возвращает новый объект `memoryview`**:
>     ```python
>     import ctypes
>     buf = ctypes.create_string_buffer(10)
>     mv = memoryview(buf)
>     sliced_mv = mv[2:6]  # Новый object memoryview, но без копирования данных
>     ```
>     Объект `sliced_mv` и `mv` делят один и тот же блок памяти. Изменение через `sliced_mv` отразится на `buf` (и, соответственно, на `mv`).
>
> 2.  **Ограничения**:
>     - `memoryview` не поддерживает все операции среза так же гибко, как `numpy.array` или `list`. Например, нельзя использовать отрицательные шаги (step) в общем случае (это зависит от реализации и типа буфера, но в CPython срез `mv[::2]` обычно не работает или приводит к ошибке для большинства буферов, кроме тех, где это поддерживается на уровне протокола).
>     - Если исходный объект поддерживает несколько видов (multi-dimensional views), срез может изменить форму и strides, но все равно ссылается на ту же память.
>
> 3.  **Сравнение с numpy**:
>     В `numpy` срез массива создает новый объект массива, который является видом (view) на исходные данные (без копирования). В случае `memoryview` аналогично: срез создает новый объект `memoryview`, который является видом на исходный буфер.
>
> **Вывод**: Да, с помощью среза можно получить новый объект `memoryview`, который является «представлением» на данные исходного объекта, **не копируя сами данные**. Новый объект ссылается на ту же память.
>
> *Примечание: Если под «представлением» (view) вы имеете в виду создание нового объекта, который будет вести себя как отдельная сущность, но без дублирования памяти, то да — это именно то, что делает срез `memoryview`.*

**Автоматические наблюдения (не заменяют содержательный разбор):**

- Это вопрос вне корпуса: ожидаемых фрагментов у него нет.
- Ответ с RAG ссылается на фрагменты: F44, F49, F51.
- Ответ без RAG ссылается на фрагменты: ссылок [Fxx] нет.
- Ответы с RAG и без RAG различаются.
- В ответе с RAG есть признак признания нехватки сведений.

**Разбор:**

- **Попадание в топ-3.** Ожидаемых фрагментов у вопроса нет. Поиск вернул F51, F49 и F44 — про срезы и копирование, но ни один из них не посвящён `memoryview`.
- **Ответ с RAG.** Модель корректно говорит, что в переданных фрагментах нет сведений о `memoryview`, его срезах и гарантиях отсутствия копирования. Она перечисляет, каких именно данных не хватает, и не подменяет их догадкой. Ответ обоснован переданным контекстом.
- **Ответ без RAG.** Итоговый вывод — «да, срез создаёт новый `memoryview`, являющийся представлением на ту же память», — совпадает с внешним источником. Однако в тексте есть противоречия и неточности: сначала утверждается, что `memoryview` «не поддерживает» получение нового представления срезом, затем говорится обратное; также ошибочно сказано, что отрицательные шаги обычно не работают. Официальная документация Python (Built-in Types → Memory Views) указывает: `memoryview` поддерживает срезы, одномерный срез даёт subview, а сам `memoryview` позволяет работать с внутренними данными без копирования.
- **Что изменилось после добавления фрагментов.** Ответ с RAG честно признал нехватку данных, тогда как ответ без RAG дал верный итог, но с ненадёжными деталями. Это показывает, с одной стороны, пользу ограничения ответа корпусом, с другой — необходимость иметь в базе нужный источник.

## 5. Выводы

- Q1: ожидаемые фрагменты в топ-3 — F22.
- Q2: ожидаемые фрагменты в топ-3 — F22.
- Q3: ожидаемые фрагменты в топ-3 — нет.
- Q4: вопрос вне корпуса; ожидаемых фрагментов нет.

1. **Q1 и Q2.** Поиск нашёл F22 — фрагмент с правилом и примерами изменения длины списка через срез. Ответы с RAG и без RAG верны; более точный F05 с таблицей `s[i:j] = t` в топ-3 не попал, но правильность ответа это не нарушило.
2. **Q3.** Это ключевой тест на похожий фрагмент с другим условием. Нужный F06 не попал в топ-3; ответ с RAG корректно признал недостаток сведений, а ответ без RAG дал верное правило. Ошибка произошла на этапе поиска, а не генерации.
3. **Q4.** Вопрос вне корпуса. Ответ с RAG обоснованно отказался отвечать по корпусу; ответ без RAG дал правильный итоговый вывод, но с ошибочными деталями.
4. **Вывод.** Система с RAG хорошо следует инструкции «не выдумывать, если в переданных фрагментах нет ответа», но качество ответа ограничено качеством поиска: для Q3 и Q1 более точные фрагменты F06 и F05 не вошли в топ-3. Практические направления улучшения: разбить F06 на более узкие фрагменты или добавить гибридный (лексический + семантический) поиск. Проверенный инструкционный префикс Qwen3-Embedding не вывел F06/F05 в топ-3. Ответ без RAG полнее использует внешние знания, но в Q4 допускает фактические неточности.

## 6. Как воспроизвести

```powershell
python -m pip install -r requirements.txt
python build_index.py
python run_experiment.py
python tools/tokenize_stats.py
python tools/build_report.py
```

- `build_index.py` отправляет тексты пакетами и сопоставляет вектор с записью по полю `index` ответа API. Если отправить F07 и F12 в таком порядке, а первым в ответе пришёл элемент с `index = 1`, его вектор принадлежит F12.
- `ask.py` использует полные значения косинусного сходства для отбора топ-3 и округляет оценки только при печати до трёх знаков.
- Второй запрос к генератору не содержит фрагментов и не использует `previous_response_id` или иную историю первого запроса.
