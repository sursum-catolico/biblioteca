def seq(t):
    if t==1:return [('a',n) for n in [10,11,12]+list(range(16,338))]
    if t==2:return [('a',n) for n in list(range(346,555))+list(range(557,563))+[571,572,573,574]+list(range(583,642))]
    if t==3:return [('b',n) for n in range(10,293)]
    if t==4:return [('b',n) for n in range(298,604)]
