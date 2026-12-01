import tkinter as tk
import math
import matplotlib
from matplotlib.figure import Figure
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends._backend_tk import NavigationToolbar2Tk
matplotlib.use('TkAgg')
import numpy as np

class TwistScrewApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Twist and Screw Analysis")
        self.root.geometry("800x600")

        self.rotating=tk.BooleanVar(value=True)
        self.translating_only=tk.BooleanVar(value=False)

        self.p=np.zeros((1,3))
        self.rpy=np.zeros((1,3))
        self.h=tk.DoubleVar(value=0.0)
        self.q=np.zeros((1,3))
        self.w_rot=np.zeros((1,3))
        self.v=np.zeros((1,3))
        self.th=tk.DoubleVar(value=0.0)
        self.dth=tk.DoubleVar(value=0.0)

    def exp_mat(self,S,theta):
        w=S[0:3,0]
        v=S[3:6,0]

        Sbr=np.array([[0, -w[2], w[1], v[0]],
                    [w[2], 0, -w[0], v[1]],
                    [-w[1], w[0], 0, v[2]],
                    [0, 0, 0, 0]])

        res=np.eye(4)+Sbr*theta+np.dot(Sbr,Sbr)*(1-math.cos(theta))+np.dot(Sbr,Sbr,Sbr)*(theta-math.sin(theta))
        return res

    def compute_screwtwist(self):
        h = self.h.get()
        qs = self.q
        w_rot = self.w_rot
        p=self.p
        rpy=self.rpy
        v=self.v

        c_roll=math.cos(rpy[0,0])
        s_roll=math.sin(rpy[0,0])
        c_pitch=math.cos(rpy[0,1])
        s_pitch=math.sin(rpy[0,1])
        c_yaw=math.cos(rpy[0,2])
        s_yaw=math.sin(rpy[0,2])

        rotmat=np.array([[c_yaw*c_pitch, c_yaw*s_pitch*s_roll-s_yaw*c_roll, c_yaw*s_pitch*c_roll+s_yaw*s_roll],
                      [s_yaw*c_pitch, s_yaw*s_pitch*s_roll+c_yaw*c_roll, s_yaw*s_pitch*c_roll-c_yaw*s_roll],
                      [-s_pitch, c_pitch*s_roll, c_pitch*c_roll]]   )

        Tsb0=np.zeros((4,4))
        Tsb0[0:3,0:3]=rotmat
        Tsb0[0:3,3]=p[0,:]

        w_rot_norm=np.linalg.norm(w_rot)
        if w_rot_norm>1e-6:
            w_rot_unit=w_rot/w_rot_norm
            Ss=np.zeros((6,1))
            Ss[0:3,0]=w_rot_unit[0,:]
            Ss[3:6,0]=np.cross(-w_rot_unit[0,:],qs[0,:])+h*w_rot_unit[0,:]

            w_rot_unit_b=np.zeros((1,3))
            w_rot_unit_b=np.dot(rotmat.T,w_rot_unit[0,:])
            qb=np.dot(rotmat.T,qs[0,:]-p[0,:])
            Sb=np.zeros((6,1))
            Sb[0:3,0]=w_rot_unit_b[0,:]
            Sb[3:6,0]=np.cross(-w_rot_unit_b[0,:],qb)+h*w_rot_unit_b[0,:]

        else:
            w_rot_unit=np.zeros((1,3))
            Ss=np.zeros((6,1))
            Ss[0:3,0]=w_rot_unit[0,:]
            Ss[3:6,0]=v[0,:]
            Sb=np.zeros((6,1))
            Sb[0:3,0]=w_rot_unit[0,:]
            Sb[3:6,0]=np.dot(rotmat.T,v[0,:])


        Tsb1_1=exp_mat(Ss,self.th.get())@Tsb0
        Tsb1_2=Tsb0@exp_mat(Sb,self.th.get())

        Vs=Ss*self.dth.get()
        Vb=Sb*self.dth.get()

        whb_draw=rotmat.T@Sb[0:3,0]
        vhb_draw=rotmat.T@Sb[3:6,0]
        wb_draw=rotmat.T@Vs[0:3,0]
        vb_draw=rotmat.T@Vs[3:6,0]


if __name__ == "__main__":
    root = tk.Tk()
    app = TwistScrewApp(root)
    root.mainloop()
