
from flask import Flask, render_template, request
from flask_socketio import SocketIO, join_room, emit
import random
import string

app = Flask(__name__)
app.config["SECRET_KEY"] = "my-secret-key"

socketio = SocketIO(app, cors_allowed_origins="*")

games = {}
players = {}


def create_board():
    return [""] * 9


@app.route("/")
def home():
    return render_template("index.html")


@socketio.on("join_game")
def join_game(data):
    room = data.get("room", "").strip().upper()

    if not room:
        room = "".join(
            random.choices(string.ascii_uppercase, k=5)
        )

    game = games.setdefault(room, {
        "board": create_board(),
        "players": {},
        "turn": "X",
        "winner": None
    })

    if request.sid not in game["players"]:
        if len(game["players"]) >= 2:
            emit("error_message", "This room is full!")
            return

        symbol = "X" if not game["players"] else "O"
        game["players"][request.sid] = symbol
        players[request.sid] = room

    join_room(room)

    emit("joined", {
        "room": room,
        "symbol": game["players"][request.sid]
    })

    emit("update_game", game, to=room)


def check_winner(board):
    combinations = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8],
        [0, 3, 6], [1, 4, 7], [2, 5, 8],
        [0, 4, 8], [2, 4, 6]
    ]

    for a, b, c in combinations:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]

    if all(board):
        return "DRAW"

    return None


@socketio.on("make_move")
def make_move(data):
    room = players.get(request.sid)

    if not room or room not in games:
        return

    game = games[room]
    symbol = game["players"].get(request.sid)

    if (
        symbol != game["turn"]
        or game["winner"]
    ):
        return

    position = data.get("position")

    if not isinstance(position, int) or not 0 <= position < 9:
        return

    if game["board"][position]:
        return

    game["board"][position] = symbol

    game["winner"] = check_winner(game["board"])

    if not game["winner"]:
        game["turn"] = "O" if symbol == "X" else "X"

    emit("update_game", game, to=room)


@socketio.on("disconnect")
def disconnect():
    room = players.pop(request.sid, None)

    if room and room in games:
        game = games[room]
        game["players"].pop(request.sid, None)

        emit("player_left", to=room)

        if not game["players"]:
            del games[room]


if __name__ == "__main__":
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=True
    )
