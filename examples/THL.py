import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from automata.fa.dfa import DFA

automate = DFA(
states={'1', '2', '3'},
input_symbols={'a', 'b'},
transitions={
'1': {'a': '2', 'b': '3'},
'2': {'a': '2', 'b': '3'},
'3': {'a': '3', 'b': '3'}
},

initial_state='1',
final_states={'2'}
)
fig= automate.show_diagram()
fig.draw("test.png", prog="dot")
img = mpimg.imread("test.png")
plt.figure(figsize=(8, 8))
plt.imshow(img)
plt.axis("off")
