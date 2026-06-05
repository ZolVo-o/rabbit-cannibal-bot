# 🔑 Настройка SSH для GitHub

## Ваш SSH ключ сгенерирован!

SSH ключ находится в файле: `ssh_key.txt`

## Добавьте ключ в GitHub:

### Шаг 1: Скопируйте ключ
Откройте файл `ssh_key.txt` и скопируйте **ВСЮ** строку (она начинается с `ssh-ed25519`)

### Шаг 2: Добавьте в GitHub
1. Зайдите на GitHub: https://github.com/settings/keys
2. Нажмите **"New SSH key"** (зелёная кнопка)
3. Заполните:
   - **Title**: `Arch Linux - Bot Development` (или любое название)
   - **Key**: вставьте скопированный ключ
4. Нажмите **"Add SSH key"**
5. Подтвердите пароль GitHub, если попросит

### Шаг 3: Проверьте соединение
После добавления ключа выполните команду:
```bash
ssh -T git@github.com
```

Должно появиться:
```
Hi ZolVo-o! You've successfully authenticated, but GitHub does not provide shell access.
```

### Шаг 4: Загрузите код
После успешной проверки выполните:
```bash
git push -u origin main
```

## Готово! 🎉

Ваш код будет загружен на GitHub!

---

**Примечание**: SSH ключ хранится в `~/.ssh/id_ed25519` (приватный, НЕ делитесь им!)
