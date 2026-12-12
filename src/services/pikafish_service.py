
# services/pikafish_service.py

import asyncio
import re

from config.settings import Settings


class PikafishService:

    _instance: "PikafishService | None" = None

    @classmethod
    def get_instance(cls) -> "PikafishService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.process: asyncio.subprocess.Process | None = None
        self._started = False
        self._lock = asyncio.Lock()

    # ---------------------------------------------------------
    # CICLO DE VIDA
    # ---------------------------------------------------------

    async def start(self):
        if self._started and self.process and self.process.returncode is None:
            return

        self.process = await asyncio.create_subprocess_exec(
            Settings.PIKAFISH_PATH,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )

        await self._send("uci")
        await self._read_until("uciok")

        await self._send(
            f"setoption name EvalFile value {Settings.PIKAFISH_EVAL_FILE}"
        )

        await self._send(
            f"setoption name Threads value {Settings.PIKAFISH_THREADS}"
        )

        await self._send(
            f"setoption name Hash value {Settings.PIKAFISH_HASH}"
        )

        await self._send("isready")
        await self._read_until("readyok")

        self._started = True

    async def stop(self):
        if not self.process:
            return

        process = self.process

        try:
            if process.returncode is None:
                process.terminate()
                await process.wait()

        except ProcessLookupError:
            pass

        finally:
            self.process = None
            self._started = False

    # ---------------------------------------------------------
    # COMANDOS UCI
    # ---------------------------------------------------------

    async def _send(self, cmd: str):
        if not self.process or not self.process.stdin:
            raise RuntimeError("Pikafish no está iniciado.")

        self.process.stdin.write((cmd + "\n").encode())
        await self.process.stdin.drain()

    async def _read_until(self, token: str) -> str:
        if not self.process or not self.process.stdout:
            raise RuntimeError("Pikafish no está iniciado.")

        while True:
            raw = await self.process.stdout.readline()

            if not raw:
                raise RuntimeError("Pikafish ha cerrado la salida.")

            line = raw.decode(errors="replace").strip()

            if not line:
                continue

            print("PIKAFISH:", line)

            if line.startswith(token):
                return line

    async def _prepare_position(self, position: str):
        await self._send("ucinewgame")
        await self._send("isready")
        await self._read_until("readyok")

        position = position.strip()

        if position.startswith("fen "):
            await self._send(f"position {position}")
        else:
            await self._send(f"position fen {position}")

    # ---------------------------------------------------------
    # MEJOR JUGADA
    # ---------------------------------------------------------

    async def best_move(
        self,
        position: str,
        movetime_ms: int | None = None
    ) -> str:

        async with self._lock:
            await self.start()

            mt = movetime_ms or Settings.PIKAFISH_MOVETIME

            await self._prepare_position(position)
            await self._send(f"go movetime {mt}")

            line = await self._read_until("bestmove")

            match = re.search(
                r'^bestmove\s+([a-i][0-9][a-i][0-9]|0000)\b',
                line
            )

            if not match:
                raise RuntimeError(
                    f"Respuesta inválida de Pikafish: {line}"
                )

            move = match.group(1)

            if move == "0000":
                raise RuntimeError(
                    "Pikafish no encuentra movimientos legales."
                )

            return move

    # ---------------------------------------------------------
    # ANÁLISIS DE POSICIONES
    # ---------------------------------------------------------

    async def analyze(self, position: str, depth: int = 15) -> list[dict]:
        await self.start()

        await self._send("ucinewgame")
        await self._send("isready")
        await self._read_until("readyok")

        await self._send(f"position fen {position}")
        await self._send(f"go depth {depth}")

        lines = []

        while True:
            line = (
                await self.process.stdout.readline()
            ).decode().strip()

            if not line:
                continue

            print("PIKAFISH:", line)

            if line.startswith("info "):
                parsed = self._parse_info(line)

                if parsed:
                    lines.append(parsed)

            elif line.startswith("bestmove"):
                break

        return lines
    
    # ---------------------------------------------------------
    # PARSEO DE INFORMACIÓN UCI
    # ---------------------------------------------------------

    @staticmethod
    def _parse_info(line: str) -> dict:
        parts = line.split()

        result = {
            "depth": None,
            "score_cp": None,
            "score_mate": None,
            "pv": [],
        }

        if "depth" in parts:
            result["depth"] = int(parts[parts.index("depth") + 1])

        if "score" in parts:
            idx = parts.index("score")

            if idx + 2 < len(parts):
                score_type = parts[idx + 1]
                score_value = int(parts[idx + 2])

                if score_type == "cp":
                    result["score_cp"] = score_value
                elif score_type == "mate":
                    result["score_mate"] = score_value

        if "pv" in parts:
            result["pv"] = parts[parts.index("pv") + 1:]

        return result

    # ---------------------------------------------------------
    # FIJAR POSICIÓN
    # ---------------------------------------------------------

    async def set_position(self, position: str):

        async with self._lock:
            await self.start()
            await self._prepare_position(position)
