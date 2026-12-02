from collections import Counter

character_count = Counter("hello world")
print(character_count)

#Grouping students by department using defaultdict
from collections import defaultdict

students = [
    ("Alice", "CS"),
    ("Bob", "EC"),
    ("Robert", "CS"),
    ("Jake", "EC"),
    ("John", "CS")
]

grouped = defaultdict(list)

for name, department in students:
    grouped[department].append(name)

print(dict(grouped))

# Word frequency counter from a text file.
file_path = r"Practice\sample.txt"

with open(file_path, "r") as file:
    text = file.read().lower()

words = text.split()

word_counts = Counter(words)

for word, count in word_counts.most_common(10):
    print(f"{word}: {count}")

#Leaderboard using named tuple
from collections import namedtuple

Player = namedtuple("Player", ["name", "score"])

players = [
    Player("Alice", 85),
    Player("Bob", 92),
    Player("Robert", 78),
    Player("Jake", 95),
    Player("John", 88)
]

leaderboard = sorted(players, key=lambda player: player.score, reverse=True)

for rank, player in enumerate(leaderboard, start=1):
    print(f"{rank}. {player.name} - {player.score}")