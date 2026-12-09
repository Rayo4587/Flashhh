import sys
OFF={'cam1':(6.640,6.608),'cam2':(14.850,14.880),'cam3':(1.144,1.167)}
def off(cam,t_wav):
    a,b=OFF[cam]; return a+(b-a)*(t_wav-600)/2400
def to_cam(cam,t_cam1):
    w=t_cam1+off('cam1',t_cam1+6.63); return w-off(cam,w)
if __name__=='__main__':
    cam,t=sys.argv[1],float(sys.argv[2]); print(f'{to_cam(cam,t):.3f}')
