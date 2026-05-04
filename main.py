import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
from urllib import error, parse, request

FAVORITES_FILE = "favorites.json"


class GitHubUserFinderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GitHub User Finder")
        self.root.geometry("1000x650")

        self.search_var = tk.StringVar()

        self.search_results = []
        self.favorites = []

        self._build_ui()
        self.load_favorites(show_message=False)

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        search_frame = ttk.LabelFrame(main, text="Поиск пользователя GitHub", padding=10)
        search_frame.pack(fill="x")

        ttk.Label(search_frame, text="Логин или запрос:").grid(row=0, column=0, padx=4, pady=4, sticky="w")
        entry = ttk.Entry(search_frame, textvariable=self.search_var, width=45)
        entry.grid(row=0, column=1, padx=4, pady=4, sticky="w")
        entry.bind("<Return>", lambda _: self.search_users())

        ttk.Button(search_frame, text="Найти", command=self.search_users).grid(row=0, column=2, padx=6, pady=4)

        center = ttk.Frame(main)
        center.pack(fill="both", expand=True, pady=(10, 0))

        left = ttk.LabelFrame(center, text="Результаты поиска", padding=10)
        left.pack(side="left", fill="both", expand=True)

        self.results_list = tk.Listbox(left, height=18)
        self.results_list.pack(fill="both", expand=True)

        left_buttons = ttk.Frame(left)
        left_buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(left_buttons, text="Добавить в избранное", command=self.add_to_favorites).pack(side="left", padx=4)

        right = ttk.LabelFrame(center, text="Избранные пользователи", padding=10)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))

        self.favorites_list = tk.Listbox(right, height=18)
        self.favorites_list.pack(fill="both", expand=True)

        right_buttons = ttk.Frame(right)
        right_buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(right_buttons, text="Удалить из избранного", command=self.remove_from_favorites).pack(side="left", padx=4)

        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=(10, 0))
        ttk.Button(controls, text="Сохранить избранное", command=self.save_favorites).pack(side="left", padx=4)
        ttk.Button(controls, text="Загрузить избранное", command=self.load_favorites).pack(side="left", padx=4)

    def search_users(self):
        query = self.search_var.get().strip()
        if not query:
            messagebox.showerror("Ошибка", "Поле поиска не должно быть пустым.")
            return

        encoded_query = parse.quote(query)
        url = f"https://api.github.com/search/users?q={encoded_query}&per_page=30"

        try:
            req = request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "TkGitHubUserFinder/1.0"})
            with request.urlopen(req, timeout=15) as response:
                payload = response.read().decode("utf-8")
            data = json.loads(payload)
        except error.HTTPError as err:
            messagebox.showerror("Ошибка API", f"HTTP ошибка: {err.code}")
            return
        except error.URLError as err:
            messagebox.showerror("Ошибка сети", f"Не удалось подключиться к GitHub API: {err.reason}")
            return
        except json.JSONDecodeError:
            messagebox.showerror("Ошибка", "GitHub API вернул некорректный JSON.")
            return

        items = data.get("items", [])
        if not isinstance(items, list):
            messagebox.showerror("Ошибка", "Некорректный формат ответа API.")
            return

        self.search_results = []
        self.results_list.delete(0, tk.END)

        for user in items:
            if not isinstance(user, dict):
                continue
            login = str(user.get("login", "")).strip()
            html_url = str(user.get("html_url", "")).strip()
            user_type = str(user.get("type", "")).strip() or "User"
            if not login:
                continue
            record = {"login": login, "html_url": html_url, "type": user_type}
            self.search_results.append(record)
            self.results_list.insert(tk.END, f"{login} ({user_type})")

        if not self.search_results:
            messagebox.showinfo("Результат", "Пользователи не найдены.")

    def add_to_favorites(self):
        selection = self.results_list.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Сначала выберите пользователя из результатов.")
            return

        index = selection[0]
        if index < 0 or index >= len(self.search_results):
            return

        user = self.search_results[index]
        if any(fav["login"].lower() == user["login"].lower() for fav in self.favorites):
            messagebox.showinfo("Информация", "Пользователь уже в избранном.")
            return

        self.favorites.append(user)
        self._render_favorites()

    def remove_from_favorites(self):
        selection = self.favorites_list.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Сначала выберите пользователя из избранного.")
            return

        index = selection[0]
        if 0 <= index < len(self.favorites):
            del self.favorites[index]
            self._render_favorites()

    def _render_favorites(self):
        self.favorites_list.delete(0, tk.END)
        for user in self.favorites:
            self.favorites_list.insert(tk.END, f"{user['login']} ({user['type']})")

    def save_favorites(self):
        try:
            with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
                json.dump(self.favorites, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Успех", f"Избранное сохранено в {os.path.abspath(FAVORITES_FILE)}")
        except OSError as err:
            messagebox.showerror("Ошибка", f"Не удалось сохранить избранное: {err}")

    def load_favorites(self, show_message=True):
        if not os.path.exists(FAVORITES_FILE):
            self.favorites = []
            self._render_favorites()
            if show_message:
                messagebox.showwarning("Внимание", "Файл favorites.json не найден.")
            return

        try:
            with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, list):
                raise ValueError("Некорректный формат favorites.json")

            validated = []
            seen = set()
            for item in data:
                if not isinstance(item, dict):
                    continue
                login = str(item.get("login", "")).strip()
                html_url = str(item.get("html_url", "")).strip()
                user_type = str(item.get("type", "")).strip() or "User"
                key = login.lower()
                if login and key not in seen:
                    validated.append({"login": login, "html_url": html_url, "type": user_type})
                    seen.add(key)

            self.favorites = validated
            self._render_favorites()
            if show_message:
                messagebox.showinfo("Успех", "Избранное загружено.")
        except (OSError, json.JSONDecodeError, ValueError) as err:
            messagebox.showerror("Ошибка", f"Не удалось загрузить избранное: {err}")


if __name__ == "__main__":
    root = tk.Tk()
    app = GitHubUserFinderApp(root)
    root.mainloop()
