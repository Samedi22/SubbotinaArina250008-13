"""Игра «Камень, ножницы, бумага» с минималистичным интерфейсом Tkinter.

Запуск: python main.py
Журнал событий: game.log (создаётся автоматически рядом с программой).
"""

from __future__ import annotations

import logging
import random
import tkinter as tk
from functools import wraps
from pathlib import Path
from tkinter import messagebox
from typing import Any, Callable, Optional


# ============================================================
# ЖУРНАЛИРОВАНИЕ
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
LOG_FILE = BASE_DIR / "game.log"

logger = logging.getLogger("rock_paper_scissors")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%d.%m.%Y %H:%M:%S",
        )
    )
    logger.addHandler(file_handler)


def logged(method: Callable[..., Any]) -> Callable[..., Any]:
    """Логирует запуск, успешное выполнение и ошибки каждого метода."""
    @wraps(method)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger.info("METHOD | %s | START", method.__qualname__)
        try:
            result = method(*args, **kwargs)
            logger.info("METHOD | %s | SUCCESS", method.__qualname__)
            return result
        except Exception:
            logger.exception("METHOD | %s | ERROR", method.__qualname__)
            raise
    return wrapper


# ============================================================
# ИГРОВАЯ ЛОГИКА
# ============================================================

class GameEngine:
    """Управляет счётом, ходами и состоянием матча независимо от GUI."""

    MOVES = ("Камень", "Ножницы", "Бумага")
    BEATS = {
        "Камень": "Ножницы",
        "Ножницы": "Бумага",
        "Бумага": "Камень",
    }
    TARGETS = (3, 5, 10)

    @logged
    def __init__(self) -> None:
        """Создаёт начальное состояние игры."""
        self.target_score = 3
        self.player_score = 0
        self.computer_score = 0
        self.round_number = 0
        self.active = False
        self.winner: Optional[str] = None
        logger.info("GAME_ENGINE | Создан игровой движок")

    @logged
    def start(self, target_score: int) -> None:
        """Начинает новую игру после проверки выбранной цели."""
        logger.info("INPUT | Целевое количество побед: %r", target_score)
        if isinstance(target_score, bool) or target_score not in self.TARGETS:
            logger.warning("VALIDATION | Недопустимая цель: %r", target_score)
            raise ValueError("Выберите игру до 3, 5 или 10 побед.")

        self.target_score = target_score
        self.player_score = 0
        self.computer_score = 0
        self.round_number = 0
        self.active = True
        self.winner = None
        logger.info("GAME | START | Игра до %d побед", target_score)

    @logged
    def play_round(
        self, player_move: str, computer_move: Optional[str] = None
    ) -> dict[str, Any]:
        """Проводит раунд; computer_move можно задать для автоматических тестов."""
        logger.info("INPUT | Ход игрока: %r", player_move)
        if not self.active:
            logger.warning("VALIDATION | Ход отклонён: игра не активна")
            raise RuntimeError("Сначала начните новую игру.")
        if player_move not in self.MOVES:
            logger.warning("VALIDATION | Неизвестный ход игрока: %r", player_move)
            raise ValueError("Выберите Камень, Ножницы или Бумагу.")

        if computer_move is None:
            computer_move = random.choice(self.MOVES)
        elif computer_move not in self.MOVES:
            logger.warning("VALIDATION | Некорректный ход компьютера: %r", computer_move)
            raise ValueError("Некорректный ход компьютера.")

        logger.info("GENERATED | Ход компьютера: %s", computer_move)
        self.round_number += 1

        if player_move == computer_move:
            result = "draw"
            result_text = "Ничья"
        elif self.BEATS[player_move] == computer_move:
            result = "player"
            result_text = "Раунд за вами"
            self.player_score += 1
        else:
            result = "computer"
            result_text = "Раунд за компьютером"
            self.computer_score += 1

        if self.player_score >= self.target_score:
            self.active = False
            self.winner = "player"
        elif self.computer_score >= self.target_score:
            self.active = False
            self.winner = "computer"

        data = {
            "round": self.round_number,
            "player_move": player_move,
            "computer_move": computer_move,
            "result": result,
            "result_text": result_text,
            "player_score": self.player_score,
            "computer_score": self.computer_score,
            "target_score": self.target_score,
            "game_over": not self.active,
            "winner": self.winner,
        }
        logger.info(
            "ROUND | №%d | Игрок=%s | Компьютер=%s | Результат=%s | Счёт=%d:%d",
            self.round_number,
            player_move,
            computer_move,
            result,
            self.player_score,
            self.computer_score,
        )
        logger.info("OUTPUT | %s | Счёт %d:%d", result_text,
                    self.player_score, self.computer_score)
        return data

    @logged
    def stop(self) -> dict[str, Any]:
        """Останавливает игру и возвращает зафиксированный текущий счёт."""
        if self.active:
            self.active = False
            self.winner = None
            logger.info(
                "GAME | STOP | Досрочная остановка | Счёт %d:%d | Раундов: %d",
                self.player_score,
                self.computer_score,
                self.round_number,
            )
        else:
            logger.info("GAME | STOP | Запрос при неактивной игре")
        return self.summary()

    @logged
    def summary(self) -> dict[str, Any]:
        """Возвращает текущее состояние игры для интерфейса и журнала."""
        result = {
            "target_score": self.target_score,
            "player_score": self.player_score,
            "computer_score": self.computer_score,
            "round_number": self.round_number,
            "active": self.active,
            "winner": self.winner,
        }
        logger.info("OUTPUT | Состояние игры: %s", result)
        return result


# ============================================================
# ГРАФИЧЕСКИЙ ИНТЕРФЕЙС
# ============================================================

class RockPaperScissorsApp:
    """Создаёт лаконичный интерфейс и связывает его с игровой логикой."""

    # Тёплая нейтральная палитра и один основной акцент.
    BG = "#F5F4F0"
    CARD = "#FFFFFF"
    TEXT = "#252B27"
    MUTED = "#858C85"
    LINE = "#E7E8E2"
    ACCENT = "#35634F"
    ACCENT_HOVER = "#294F3E"
    ACCENT_PALE = "#EAF1EC"
    RED = "#B65C52"
    RED_PALE = "#F7ECEA"
    GOLD = "#A97832"
    GOLD_PALE = "#F7F1E5"

    @logged
    def __init__(self, root: tk.Tk) -> None:
        """Настраивает окно, игровую модель и основные элементы интерфейса."""
        self.root = root
        self.engine = GameEngine()
        self.target_var = tk.IntVar(value=3)

        self.root.title("Камень, ножницы, бумага")
        self.root.geometry("720x690")
        self.root.minsize(650, 640)
        self.root.configure(bg=self.BG)

        self._build_interface()
        self._set_game_controls(False)
        self._set_status("Ожидание", self.MUTED)
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)
        self.root.report_callback_exception = self._report_callback_exception
        logger.info("APP | Интерфейс создан")

    @logged
    def _card(self, parent: tk.Widget, **kwargs: Any) -> tk.Frame:
        """Создаёт простую белую карточку с тонкой рамкой."""
        return tk.Frame(
            parent,
            bg=self.CARD,
            highlightbackground=self.LINE,
            highlightthickness=1,
            bd=0,
            **kwargs,
        )

    @logged
    def _label(
        self, parent: tk.Widget, text: str, *, size: int = 11,
        color: Optional[str] = None, bold: bool = False, **kwargs: Any
    ) -> tk.Label:
        """Создаёт подпись в едином стиле приложения."""
        return tk.Label(
            parent,
            text=text,
            bg=kwargs.pop("bg", self.CARD),
            fg=color or self.TEXT,
            font=("Segoe UI", size, "bold" if bold else "normal"),
            **kwargs,
        )

    @logged
    def _build_interface(self) -> None:
        """Размещает заголовок, настройки, табло, игровую зону и действия."""
        main = tk.Frame(self.root, bg=self.BG)
        main.pack(fill="both", expand=True, padx=38, pady=28)

        # Заголовок — без декоративных значков и лишних элементов.
        header = tk.Frame(main, bg=self.BG)
        header.pack(fill="x", pady=(0, 22))
        self._label(
            header, "МИНИ-ИГРА  /  01", size=9, color=self.ACCENT,
            bold=True, bg=self.BG,
        ).pack(anchor="w")
        self._label(
            header, "Камень, ножницы, бумага", size=23, bold=True,
            bg=self.BG,
        ).pack(anchor="w", pady=(5, 2))
        self._label(
            header, "Сыграйте короткую партию против компьютера.",
            size=10, color=self.MUTED, bg=self.BG,
        ).pack(anchor="w")

        # Настройка количества побед и запуск новой партии.
        settings = self._card(main)
        settings.pack(fill="x", pady=(0, 12))
        settings_row = tk.Frame(settings, bg=self.CARD)
        settings_row.pack(fill="x", padx=18, pady=15)

        self._label(
            settings_row, "ИГРА ДО", size=9, color=self.MUTED,
            bold=True,
        ).pack(side="left", padx=(0, 12))

        self.target_buttons: dict[int, tk.Button] = {}
        for target in GameEngine.TARGETS:
            button = tk.Button(
                settings_row,
                text=str(target),
                command=lambda value=target: self.choose_target(value),
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                bd=0,
                padx=13,
                pady=7,
                cursor="hand2",
                highlightthickness=0,
            )
            button.pack(side="left", padx=(0, 5))
            self.target_buttons[target] = button

        self._label(settings_row, "побед", size=10, color=self.MUTED).pack(side="left")

        self.start_button = tk.Button(
            settings_row,
            text="Новая игра",
            command=self.start_game,
            bg=self.ACCENT,
            fg="#FFFFFF",
            activebackground=self.ACCENT_HOVER,
            activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            bd=0,
            padx=17,
            pady=9,
            cursor="hand2",
        )
        self.start_button.pack(side="right")
        self._refresh_target_buttons()

        # Табло — два одинаковых блока с текущим счётом.
        scoreboard = self._card(main)
        scoreboard.pack(fill="x", pady=(0, 12))
        score_row = tk.Frame(scoreboard, bg=self.CARD)
        score_row.pack(fill="x", padx=22, pady=20)
        score_row.columnconfigure(0, weight=1)
        score_row.columnconfigure(1, weight=0)
        score_row.columnconfigure(2, weight=1)

        player_box = tk.Frame(score_row, bg=self.CARD)
        player_box.grid(row=0, column=0, sticky="nsew")
        self._label(player_box, "ИГРОК", size=9, color=self.MUTED, bold=True).pack()
        self.player_score_label = self._label(
            player_box, "0", size=36, color=self.ACCENT, bold=True,
        )
        self.player_score_label.pack(pady=(2, 0))

        center_box = tk.Frame(score_row, bg=self.CARD)
        center_box.grid(row=0, column=1, padx=18, sticky="nsew")
        self._label(center_box, "СЧЁТ", size=8, color=self.MUTED, bold=True).pack(pady=(3, 5))
        self._label(center_box, ":", size=22, color=self.LINE, bold=True).pack()
        self.target_label = self._label(
            center_box, "до 3", size=9, color=self.ACCENT, bold=True,
        )
        self.target_label.pack(pady=(3, 0))

        computer_box = tk.Frame(score_row, bg=self.CARD)
        computer_box.grid(row=0, column=2, sticky="nsew")
        self._label(computer_box, "КОМПЬЮТЕР", size=9, color=self.MUTED, bold=True).pack()
        self.computer_score_label = self._label(
            computer_box, "0", size=36, color=self.RED, bold=True,
        )
        self.computer_score_label.pack(pady=(2, 0))

        # Результат последнего раунда.
        result_card = self._card(main)
        result_card.pack(fill="x", pady=(0, 18))
        result_inner = tk.Frame(result_card, bg=self.CARD)
        result_inner.pack(fill="x", padx=20, pady=16)
        self.round_label = self._label(
            result_inner, "РАУНД 0", size=8, color=self.MUTED, bold=True,
        )
        self.round_label.pack(anchor="w")
        self.result_label = self._label(
            result_inner, "Ваш ход", size=16, bold=True,
        )
        self.result_label.pack(anchor="w", pady=(7, 3))
        self.details_label = self._label(
            result_inner, "Выберите один из трёх вариантов ниже.",
            size=10, color=self.MUTED,
        )
        self.details_label.pack(anchor="w")

        # Три одинаковые кнопки выбора — сдержанное оформление.
        self._label(
            main, "ВАШ ВЫБОР", size=9, color=self.MUTED, bold=True,
            bg=self.BG,
        ).pack(anchor="w", pady=(0, 8))

        moves_row = tk.Frame(main, bg=self.BG)
        moves_row.pack(fill="x")
        self.move_buttons: dict[str, tk.Button] = {}
        for move in GameEngine.MOVES:
            button = tk.Button(
                moves_row,
                text=move,
                command=lambda value=move: self.play_move(value),
                bg=self.CARD,
                fg=self.TEXT,
                activebackground=self.ACCENT_PALE,
                activeforeground=self.ACCENT,
                disabledforeground="#AEB4AE",
                font=("Segoe UI", 11, "bold"),
                relief="flat",
                bd=0,
                highlightbackground=self.LINE,
                highlightthickness=1,
                padx=8,
                pady=15,
                cursor="hand2",
                state="disabled",
            )
            button.pack(side="left", expand=True, fill="x", padx=(0, 8))
            self.move_buttons[move] = button

        # Нижняя строка с остановкой партии и состоянием.
        footer = tk.Frame(main, bg=self.BG)
        footer.pack(fill="x", pady=(17, 0))
        self.stop_button = tk.Button(
            footer,
            text="Завершить игру",
            command=self.stop_game,
            bg=self.BG,
            fg=self.RED,
            activebackground=self.RED_PALE,
            activeforeground=self.RED,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            padx=0,
            pady=5,
            cursor="hand2",
            state="disabled",
        )
        self.stop_button.pack(side="left")
        self.status_label = self._label(
            footer, "ОЖИДАНИЕ", size=8, color=self.MUTED, bold=True,
            bg=self.BG,
        )
        self.status_label.pack(side="right")

        self._label(
            main, "Все ходы и результаты сохраняются в game.log",
            size=8, color=self.MUTED, bg=self.BG,
        ).pack(anchor="w", pady=(15, 0))

    @logged
    def _refresh_target_buttons(self) -> None:
        """Подсвечивает выбранную цель матча и обновляет состояние кнопок."""
        selected = self.target_var.get()
        enabled = not self.engine.active
        for target, button in self.target_buttons.items():
            is_selected = target == selected
            button.configure(
                bg=self.ACCENT if is_selected else "#F1F2EE",
                fg="#FFFFFF" if is_selected else self.TEXT,
                activebackground=self.ACCENT_HOVER if is_selected else self.LINE,
                activeforeground="#FFFFFF" if is_selected else self.TEXT,
                state="normal" if enabled else "disabled",
                disabledforeground="#AEB4AE",
            )

    @logged
    def choose_target(self, target: int) -> None:
        """Сохраняет выбранную цель до начала следующей игры."""
        logger.info("INPUT | Выбор цели: %s побед", target)
        if self.engine.active:
            logger.warning("VALIDATION | Нельзя менять цель во время игры")
            return
        if target not in GameEngine.TARGETS:
            logger.warning("VALIDATION | Недопустимая цель: %r", target)
            return
        self.target_var.set(target)
        self._refresh_target_buttons()
        logger.info("OUTPUT | Выбрана игра до %d побед", target)

    @logged
    def _set_status(self, text: str, color: str) -> None:
        """Обновляет короткий индикатор состояния игры."""
        self.status_label.configure(text=text.upper(), fg=color)
        logger.info("OUTPUT | Статус: %s", text)

    @logged
    def _set_game_controls(self, active: bool) -> None:
        """Включает игровые кнопки и кнопку остановки только во время партии."""
        state = "normal" if active else "disabled"
        for button in self.move_buttons.values():
            button.configure(state=state)
        self.stop_button.configure(state=state)
        self._refresh_target_buttons()
        logger.info("OUTPUT | Игровые элементы: %s", state)

    @logged
    def _refresh_score(self) -> None:
        """Обновляет счёт и цель на табло."""
        self.player_score_label.configure(text=str(self.engine.player_score))
        self.computer_score_label.configure(text=str(self.engine.computer_score))
        self.target_label.configure(text=f"до {self.engine.target_score}")
        logger.info(
            "OUTPUT | Счёт: %d:%d, цель: %d",
            self.engine.player_score,
            self.engine.computer_score,
            self.engine.target_score,
        )

    @logged
    def start_game(self) -> None:
        """Запускает новую партию после подтверждения сброса текущей."""
        target = self.target_var.get()
        logger.info("INPUT | Запуск новой игры, цель: %s", target)
        if self.engine.active:
            confirmed = messagebox.askyesno(
                "Начать заново?",
                "Текущая игра будет остановлена, а счёт сброшен. Продолжить?",
                parent=self.root,
            )
            logger.info("INPUT | Подтверждение перезапуска: %s", confirmed)
            if not confirmed:
                return
            self.engine.stop()

        try:
            self.engine.start(target)
        except (ValueError, TypeError) as error:
            logger.warning("VALIDATION | Не удалось начать игру: %s", error)
            messagebox.showwarning("Проверьте настройки", str(error), parent=self.root)
            return

        self._refresh_score()
        self.round_label.configure(text="РАУНД 0")
        self.result_label.configure(text="Партия началась", fg=self.TEXT)
        self.details_label.configure(
            text=f"Первым до {target} побед. Сделайте свой ход."
        )
        self._set_status("Игра идёт", self.ACCENT)
        self._set_game_controls(True)
        self.start_button.configure(text="Начать заново")
        logger.info("OUTPUT | Новая партия запущена")

    @logged
    def play_move(self, player_move: str) -> None:
        """Проводит выбранный ход, обновляет счёт и проверяет конец игры."""
        logger.info("INPUT | Игрок выбрал: %s", player_move)
        if not self.engine.active:
            logger.warning("VALIDATION | Ход отклонён: игра не активна")
            messagebox.showinfo(
                "Игра не начата", "Сначала нажмите «Новая игра».", parent=self.root
            )
            return

        try:
            data = self.engine.play_round(player_move)
        except (ValueError, RuntimeError) as error:
            logger.warning("GAME | Ход не выполнен: %s", error)
            messagebox.showwarning("Не удалось сделать ход", str(error), parent=self.root)
            return

        self.round_label.configure(text=f"РАУНД {data['round']}")
        self._refresh_score()

        if data["result"] == "player":
            color = self.ACCENT
        elif data["result"] == "computer":
            color = self.RED
        else:
            color = self.GOLD

        score_text = f"Счёт: {data['player_score']} : {data['computer_score']}"
        self.result_label.configure(text=data["result_text"], fg=color)
        self.details_label.configure(
            text=(
                f"Вы: {data['player_move'].lower()}  ·  "
                f"Компьютер: {data['computer_move'].lower()}  ·  {score_text}"
            )
        )
        logger.info("OUTPUT | %s | %s", data["result_text"], self.details_label.cget("text"))

        if data["game_over"]:
            self._finish_game(data["winner"])

    @logged
    def _finish_game(self, winner: Optional[str]) -> None:
        """Показывает победителя матча и блокирует повторные ходы."""
        self._set_game_controls(False)
        final_score = f"{self.engine.player_score} : {self.engine.computer_score}"
        if winner == "player":
            title = "Вы выиграли партию"
            color = self.ACCENT
            dialog_title = "Победа"
        else:
            title = "Победил компьютер"
            color = self.RED
            dialog_title = "Партия завершена"

        details = f"Итоговый счёт: {final_score}. Раундов сыграно: {self.engine.round_number}."
        self.result_label.configure(text=title, fg=color)
        self.details_label.configure(text=details)
        self._set_status("Партия завершена", self.MUTED)
        logger.info(
            "GAME | FINISH | Победитель=%s | Счёт=%s | Раундов=%d",
            winner, final_score, self.engine.round_number,
        )
        messagebox.showinfo(dialog_title, details, parent=self.root)

    @logged
    def stop_game(self) -> None:
        """Досрочно останавливает матч и фиксирует текущий счёт."""
        logger.info("INPUT | Пользователь запросил остановку игры")
        if not self.engine.active:
            logger.info("GAME | Остановка отклонена: активной игры нет")
            return

        summary = self.engine.stop()
        final_score = f"{summary['player_score']} : {summary['computer_score']}"
        self._set_game_controls(False)
        self.result_label.configure(text="Партия остановлена", fg=self.GOLD)
        self.details_label.configure(
            text=f"Счёт зафиксирован: {final_score}. Раундов сыграно: {summary['round_number']}."
        )
        self._set_status("Остановлено", self.MUTED)
        logger.info("OUTPUT | Досрочная остановка | Счёт: %s", final_score)
        messagebox.showinfo(
            "Партия остановлена",
            f"Игра завершена досрочно.\n\nИтоговый счёт: {final_score}",
            parent=self.root,
        )

    @logged
    def _report_callback_exception(
        self, exception_type: type[BaseException], exception: BaseException,
        traceback: Any,
    ) -> None:
        """Записывает ошибку GUI-обработчика и показывает понятное сообщение."""
        logger.error(
            "GUI_CALLBACK | Необработанная ошибка",
            exc_info=(exception_type, exception, traceback),
        )
        messagebox.showerror(
            "Ошибка программы",
            f"Произошла ошибка: {exception}\nПодробности записаны в game.log.",
            parent=self.root,
        )

    @logged
    def close_window(self) -> None:
        """Фиксирует счёт активной игры и корректно закрывает окно."""
        if self.engine.active:
            summary = self.engine.stop()
            logger.info(
                "GAME | WINDOW_CLOSE | Счёт %d:%d | Раундов: %d",
                summary["player_score"], summary["computer_score"],
                summary["round_number"],
            )
        logger.info("APP | Окно закрывается")
        self.root.destroy()


# ============================================================
# ЗАПУСК ПРОГРАММЫ
# ============================================================

@logged
def main() -> None:
    """Создаёт главное окно и запускает цикл обработки событий Tkinter."""
    logger.info("APP | Запуск программы")
    try:
        root = tk.Tk()
        RockPaperScissorsApp(root)
        root.mainloop()
    except tk.TclError:
        logger.exception("APP | Не удалось запустить графический интерфейс")
        raise
    finally:
        logger.info("APP | Работа программы завершена")


if __name__ == "__main__":
    main()
