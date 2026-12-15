# Thêm "chế độ gõ chữ" (bật/tắt bằng F2) vào FreeJ2ME-Plus
p = 'src/org/recompile/freej2me/FreeJ2ME.java'
s = open(p, encoding='utf-8', newline='').read()

def add_after(head, code):
    global s
    i = s.index(head)
    i = s.index('if(fjGUI.hasLoadedFile())', i)
    i = s.index('{', i) + 1
    s = s[:i] + code + s[i:]

add_after('protected void pressKey(', '''
            if(e.getKeyCode() == KeyEvent.VK_F2)
            {
                typing = !typing;
                main.setTitle(typing ? "DANG GO CHU (F2 de tat)" : "FreeJ2ME-Plus");
                return;
            }
            if(typing)
            {
                int c = e.getKeyChar();
                if(c == 8) { c = -8; } // Backspace: phím xóa kiểu Nokia
                if(c == -8 || (c >= 32 && c < 127))
                {
                    typed.put(e.getKeyCode(), c);
                    MobilePlatform.keyPressed(c);
                    return;
                }
            }
''')
add_after('protected void releaseKey(', '''
            Integer held = typed.remove(e.getKeyCode());
            if(held != null) { MobilePlatform.keyReleased(held); return; }
''')
i = s.index('protected void pressKey(')
s = s[:i] + '''private boolean typing = false;
    private final java.util.Map<Integer, Integer> typed = new java.util.HashMap<Integer, Integer>();

    ''' + s[i:]
open(p, 'w', encoding='utf-8', newline='').write(s)
