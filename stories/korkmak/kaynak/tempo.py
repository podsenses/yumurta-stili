# Kalp atışı ve müziğin ortak nabzı: girişte 132 vuruş/dk, araba durana kadar kademeli olarak 60'a iner.
import os, numpy as np
os.environ.pop('TAHMINI', None)
import render as R
S = R.OLAY['dur']; Z = np.arange(0, R.DUR + 8, .005); F = np.concatenate([[0], np.cumsum(np.interp(Z, [0, R.T[0], S], [132, 132, 60]) / 60 * .005)[:-1]])
def an(v): return float(np.interp(v, F, Z))          # v. vuruşun zamanı
def vurus_no(t): return float(np.interp(t, Z, F))
