"""Week 14 texts of the interface in one place · every member adds the texts of his feature here.
One line = ("English", "Русский", "Қазақша", "中文"). Rules = texts with a changing part {0}.
booking/i18n.py adds them to RU, KK and ZH, so the test "all dictionaries have the same texts" stays green."""

TEXTS = [
    # Radmir · theme and language
    ("Theme", "Тема", "Тақырып", "主题"),
    ("Dark", "Тёмная", "Қараңғы", "深色"),
    ("Light", "Светлая", "Жарық", "浅色"),
    ("System", "Как в системе", "Жүйедегідей", "跟随系统"),
    ("Language and theme are saved on this device and in your account.",
     "Язык и тема сохраняются на этом устройстве и в аккаунте.",
     "Тіл мен тақырып осы құрылғыда және аккаунтта сақталады.",
     "语言和主题会保存在此设备和你的账户中。"),
    ("Settings", "Настройки", "Баптаулар", "设置"),
    ("Language", "Язык", "Тіл", "语言"),
]

RULES = [
]
