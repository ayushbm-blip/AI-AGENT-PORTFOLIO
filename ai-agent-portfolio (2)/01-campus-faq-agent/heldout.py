"""Questions written after the fix, to check it on unseen wording."""
from agent import answer
for q in ["How many seats are there in Information Technology?", "What is the college address?",
          "How much do TFWS students pay?", "Can you tell me the library journals count?",
          "Which email should I write to for admission?", "Is there a swimming pool?",
          "What is the bus route to campus?", "Who teaches data structures?",
          "What is the fee for hostel students?", "What is the M.Tech fee?"]:
    print(q, "->", answer(q)[0])
