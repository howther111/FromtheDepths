import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
from PIL import Image, ImageDraw, ImageTk
import re

CELL = 50

def generate(cols, rows, color, border, background, shape="楕円形"):
    if cols < 1 or rows < 1 or cols * rows > 10000:
        raise ValueError('縦横は正の整数、合計1万マス以内にしてください。')
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        raise ValueError('色は #FFFFFF 形式で指定してください。')
    im = Image.new('RGBA', (cols*CELL, rows*CELL), (255,255,255,255 if background == '白地' else 0))
    d = ImageDraw.Draw(im)
    w, h = im.size
    # Determine whether the ellipse intersects each closed cell rectangle.
    cx, cy = (w-1)/2, (h-1)/2
    rx, ry = cx-1, cy-1
    for row in range(rows):
        for col in range(cols):
            x0,y0=col*CELL,row*CELL
            x1,y1=x0+CELL,y0+CELL
            nearx=max(x0-cx,0,cx-x1)
            neary=max(y0-cy,0,cy-y1)
            farx=max(abs(x0-cx),abs(x1-cx))
            fary=max(abs(y0-cy),abs(y1-cy))
            power = 1 if shape == "二次関数形" else 2
            if (nearx/rx)**2+(neary/ry)**power <= 1 <= (farx/rx)**2+(fary/ry)**power:
                d.rectangle((x0,y0,x1-1,y1-1),fill=color)
    if border != 'オフ（なし）':
        xs = [min(x*CELL,w-1) for x in range(cols+1)]
        ys = [min(y*CELL,h-1) for y in range(rows+1)]
        for x in xs:
            if border == '点線':
                for y in range(0,h,5):
                    d.line((x,y,x,min(y+1,h-1)),fill=color)
            else:
                d.line((x,0,x,h-1),fill=color)
        for y in ys:
            if border == '点線':
                for x in range(0,w,5):
                    d.line((x,y,min(x+1,w-1),y),fill=color)
            else:
                d.line((0,y,w-1,y),fill=color)
    return im

class App:
    def __init__(self, root):
        self.root=root
        root.title('スクウェア画像ジェネレーター')
        root.geometry('740x820')
        root.minsize(540,650)
        f=ttk.Frame(root,padding=16); f.pack(fill='x')
        self.shape=tk.StringVar(value='楕円形')
        self.cols=tk.StringVar(value='15'); self.rows=tk.StringVar(value='18')
        self.color=tk.StringVar(value='#000000'); self.border=tk.StringVar(value='オン（実線）'); self.bg=tk.StringVar(value='透過')
        for i,(label,var) in enumerate([('横のマス数',self.cols),('縦のマス数',self.rows),('塗りつぶし・枠線の色',self.color)]):
            ttk.Label(f,text=label).grid(row=i,column=0,sticky='w',pady=5)
            ttk.Entry(f,textvariable=var,width=18).grid(row=i,column=1,sticky='w',padx=12)
        ttk.Button(f,text='色を選択',command=self.pick).grid(row=2,column=2)
        for i,(label,var,values) in enumerate([('形状',self.shape,['楕円形','二次関数形']),('スクウェア外枠',self.border,['オン（実線）','オフ（なし）','点線']),('背景',self.bg,['白地','透過'])],3):
            ttk.Label(f,text=label).grid(row=i,column=0,sticky='w',pady=5)
            ttk.Combobox(f,textvariable=var,values=values,state='readonly',width=17).grid(row=i,column=1,sticky='w',padx=12)
        ttk.Label(f,text='1マス：50 × 50 px ／ 曲線の輪郭が通るマスを塗りつぶし').grid(row=6,column=0,columnspan=3,sticky='w',pady=8)
        ttk.Button(f,text='プレビュー更新',command=self.preview).grid(row=7,column=0,pady=8)
        ttk.Button(f,text='PNG画像を保存',command=self.save).grid(row=7,column=1,pady=8)
        self.info=ttk.Label(root); self.info.pack()
        self.canvas=tk.Canvas(root,bg='#dddddd',highlightthickness=0); self.canvas.pack(fill='both',expand=True,padx=16,pady=12)
        self.canvas.bind('<Configure>',lambda e:self.show() if hasattr(self,'im') else None)
        self.preview()
    def pick(self):
        c=colorchooser.askcolor(color=self.color.get(),parent=self.root)[1]
        if c: self.color.set(c.upper()); self.preview()
    def make(self):
        return generate(int(self.cols.get()),int(self.rows.get()),self.color.get(),self.border.get(),self.bg.get(),self.shape.get())
    def preview(self):
        try: self.im=self.make(); self.show()
        except (ValueError,MemoryError) as e: messagebox.showerror('入力エラー',str(e))
    def show(self):
        im=self.im.copy(); im.thumbnail((max(1,self.canvas.winfo_width()-12),max(1,self.canvas.winfo_height()-12)),Image.Resampling.LANCZOS)
        bg=Image.new('RGBA',im.size,'white'); d=ImageDraw.Draw(bg)
        for y in range(0,im.height,12):
            for x in range(0,im.width,12):
                if (x//12+y//12)%2: d.rectangle((x,y,x+11,y+11),fill='#bcbcbc')
        bg.alpha_composite(im); self.photo=ImageTk.PhotoImage(bg)
        self.canvas.delete('all'); self.canvas.create_image(self.canvas.winfo_width()/2,self.canvas.winfo_height()/2,image=self.photo)
        self.info.config(text=f'出力サイズ：{self.im.width} × {self.im.height} px')
    def save(self):
        try:
            im=self.make()
            path=filedialog.asksaveasfilename(defaultextension='.png',filetypes=[('PNG画像','*.png')],initialfile=f'square_{im.width}x{im.height}.png')
            if path: im.save(path); messagebox.showinfo('保存完了',f'保存しました。\n{path}')
        except (ValueError,OSError,MemoryError) as e: messagebox.showerror('エラー',str(e))

if __name__ == '__main__':
    root=tk.Tk(); App(root); root.mainloop()
