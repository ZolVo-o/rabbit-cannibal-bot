# 📤 Инструкция по загрузке на GitHub

## Шаг 1: Создайте репозиторий на GitHub

1. Зайдите на https://github.com
2. Нажмите **"New"** (или "+" → "New repository")
3. Заполните:
   - Repository name: `rabbit-cannibal-bot` (или любое другое название)
   - Description: `Telegram-бот «Заяц-людоед» с системой эволюции, дуэлей и босс-файтов`
   - Visibility: **Public** (или Private, если хотите приватный)
   - ❌ **НЕ** добавляйте README, .gitignore, лицензию (у нас уже есть)
4. Нажмите **"Create repository"**

## Шаг 2: Свяжите локальный репозиторий с GitHub

GitHub покажет инструкции. Используйте команды из раздела 
**"…or push an existing repository from the command line"**

Скопируйте URL вашего репозитория (он будет выглядеть как):
```
https://github.com/ВАШ_USERNAME/rabbit-cannibal-bot.git
```

Затем выполните команды:

```bash
# Добавьте удалённый репозиторий
git remote add origin https://github.com/ВАШ_USERNAME/rabbit-cannibal-bot.git

# Загрузите код
git push -u origin main
```

## Шаг 3: Введите учётные данные

При первой загрузке Git может запросить:
- **Username**: ваш логин на GitHub
- **Password**: используйте **Personal Access Token** (не обычный пароль!)

### Как создать Personal Access Token:

1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. "Generate new token" → "Generate new token (classic)"
3. Название: "Bot Upload Token"
4. Выберите срок действия: 90 days (или больше)
5. Поставьте галочку: ✅ **repo** (полный доступ к репозиториям)
6. "Generate token"
7. **СКОПИРУЙТЕ ТОКЕН СРАЗУ** (больше не покажут!)
8. Используйте его вместо пароля

## Альтернатива: SSH ключ

Если хотите не вводить пароль каждый раз, настройте SSH:

```bash
# Генерация ключа
ssh-keygen -t ed25519 -C "valentinebezugliy028@email.com"

# Добавление в ssh-agent
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519

# Скопируйте публичный ключ
cat ~/.ssh/id_ed25519.pub
```

Затем:
1. GitHub → Settings → SSH and GPG keys → "New SSH key"
2. Вставьте скопированный ключ
3. Измените URL репозитория на SSH:
```bash
git remote set-url origin git@github.com:ВАШ_USERNAME/rabbit-cannibal-bot.git
git push -u origin main
```

## Готово! 🎉

После успешной загрузки ваш бот будет доступен на GitHub.
Теперь можно задеплоить его на Render — см. QUICKSTART.md
