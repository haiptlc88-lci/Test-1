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
s = s[:i] + '''private boolean typing = true;
    private final java.util.Map<Integer, Integer> typed = new java.util.HashMap<Integer, Integer>();

    ''' + s[i:]
open(p, 'w', encoding='utf-8', newline='').write(s)

# ===== Nối mạng thật (bản gốc chỉ là khung rỗng) =====
io = 'src/javax/microedition/io/'

open(io + 'SocketConnectionImpl.java', 'w', encoding='utf-8').write('''
package javax.microedition.io;

import java.io.*;
import java.net.*;

class SocketConnectionImpl implements SocketConnection
{
    private final Socket socket = new Socket();

    SocketConnectionImpl(String url) throws IOException
    {
        int colon = url.lastIndexOf(':');
        String host = url.substring("socket://".length(), colon);
        int port = Integer.parseInt(url.substring(colon + 1).split("[;/]")[0]);
        socket.connect(new InetSocketAddress(host, port), 15000);
    }

    public InputStream openInputStream()
    {
        try { return socket.getInputStream(); } catch (IOException e) { throw new RuntimeException(e); }
    }
    public OutputStream openOutputStream()
    {
        try { return socket.getOutputStream(); } catch (IOException e) { throw new RuntimeException(e); }
    }
    public DataInputStream openDataInputStream() { return new DataInputStream(openInputStream()); }
    public DataOutputStream openDataOutputStream() { return new DataOutputStream(openOutputStream()); }
    public void close() { try { socket.close(); } catch (IOException e) { } }

    public String getAddress() { return socket.getInetAddress().getHostAddress(); }
    public String getLocalAddress() { return socket.getLocalAddress().getHostAddress(); }
    public int getLocalPort() { return socket.getLocalPort(); }
    public int getPort() { return socket.getPort(); }
    public int getSocketOption(byte option) { return 0; }
    public void setSocketOption(byte option, int value) { }
}
''')

def edit(path, old, new):
    s = open(path, encoding='utf-8', newline='').read()
    assert old in s, 'Khong tim thay: ' + old
    open(path, 'w', encoding='utf-8', newline='').write(s.replace(old, new, 1))

c = io + 'Connector.java'
edit(c, 'if (name.startsWith("http://")',
        'if (name.startsWith("socket://")) { return new SocketConnectionImpl(name); }\n\t\tif (name.startsWith("http://")')
edit(c, 'return new InputConnectionImpl(name).openInputStream();',
        'if (name.startsWith("http")) { return new HttpConnectionImpl(name).openInputStream(); }\n\t\treturn new InputConnectionImpl(name).openInputStream();')
edit(c, 'return new InputConnectionImpl(name).openDataInputStream();',
        'if (name.startsWith("http")) { return new HttpConnectionImpl(name).openDataInputStream(); }\n\t\treturn new InputConnectionImpl(name).openDataInputStream();')

# HTTP: gửi yêu cầu thật khi game bắt đầu đọc kết quả
h = io + 'HttpConnectionImpl.java'
edit(h, 'private String url, requestMethod;', '''private String url, requestMethod;
	private java.net.HttpURLConnection web;
	private final ByteArrayOutputStream body = new ByteArrayOutputStream();

	private java.net.HttpURLConnection send() throws java.io.IOException
	{
		if (web != null) { return web; }
		java.net.HttpURLConnection w = (java.net.HttpURLConnection) new java.net.URL(url).openConnection();
		w.setConnectTimeout(15000);
		w.setReadTimeout(30000);
		if (requestMethod != null) { w.setRequestMethod(requestMethod); }
		for (Map.Entry<String, String> p : requestProperty.entrySet()) { w.setRequestProperty(p.getKey(), p.getValue()); }
		if (body.size() > 0) { w.setDoOutput(true); w.getOutputStream().write(body.toByteArray()); }
		w.getResponseCode();
		web = w;
		return w;
	}''')
edit(h, 'public int getResponseCode() { return 200; }',
        'public int getResponseCode() { try { return send().getResponseCode(); } catch (java.io.IOException e) { return 503; } }')
edit(h, 'public String getHeaderField(String name) { return null; }',
        'public String getHeaderField(String name) { try { return send().getHeaderField(name); } catch (java.io.IOException e) { return null; } }')
edit(h, 'public long getLength() { return 0; }',
        'public long getLength() { try { return send().getContentLength(); } catch (java.io.IOException e) { return -1; } }')
edit(h, 'return null;\r\n\t}\r\n\r\n\tpublic DataOutputStream' if '\r\n' in open(h, newline='').read() else 'return null;\n\t}\n\n\tpublic DataOutputStream',
        '''try
		{
			java.net.HttpURLConnection w = send();
			InputStream in = w.getResponseCode() < 400 ? w.getInputStream() : w.getErrorStream();
			return in != null ? in : new ByteArrayInputStream(new byte[0]);
		}
		catch (java.io.IOException e) { throw new UnsupportedEncodingException(e.toString()); }
	}

	public DataOutputStream''')
edit(h, 'public OutputStream openOutputStream()', 'public OutputStream openOutputStream()\n\t{ return body; }\n\n\tprivate OutputStream unused()')

# ===== Giao diện gọn, co giãn màn hình, F1 mở menu =====
F = 'src/org/recompile/freej2me/FreeJ2ME.java'
def esc(t):
    return ''.join(c if ord(c) < 128 else '\\u%04x' % ord(c) for c in t)

edit(F, 'private boolean settingsChanged(boolean fromGUI)', 'boolean settingsChanged(boolean fromGUI)')
edit(F, 'main.setVisible(true);', 'new KhoUI(this, main, lcd, fjGUI).install();\n\t\tmain.setVisible(true);')
edit(F, 'if (main.isFocused())',
        'if (main.isFocused() && !(e.getComponent() instanceof javax.swing.text.JTextComponent))')
# F1: mở / đóng menu trong game (phím mềm trái / phải)
edit(F, 'if(e.getKeyCode() == KeyEvent.VK_F2)', '''if(e.getKeyCode() == KeyEvent.VK_F1)
            {
                if(!f1Down)
                {
                    f1Down = true;
                    f1Key = menuOpen ? -7 : -6;
                    menuOpen = !menuOpen;
                    MobilePlatform.keyPressed(f1Key);
                }
                return;
            }
            if(e.getKeyCode() == KeyEvent.VK_F2)''')
edit(F, 'Integer held = typed.remove(e.getKeyCode());', '''if(e.getKeyCode() == KeyEvent.VK_F1)
            {
                if(f1Down) { f1Down = false; MobilePlatform.keyReleased(f1Key); }
                return;
            }
            Integer held = typed.remove(e.getKeyCode());''')
edit(F, 'private boolean typing = true;', 'boolean typing = true, menuOpen = false;\n    private boolean f1Down = false;\n    private int f1Key;')

# Cho game biết màn hình đã đổi kích thước
edit('src/javax/microedition/lcdui/Displayable.java', 'public void doSizeChanged(int width, int height)', '''public void newScreen(int w, int h)
	{
		platformImage = MobilePlatform.getLcdBackbuffer();
		graphics = platformImage.getMIDPGraphics();
		width = w; // game có thể ghi đè sizeChanged mà không gọi lại lớp cha
		height = h;
		doSizeChanged(w, h);
	}

	public void doSizeChanged(int width, int height)''')
edit('src/javax/microedition/lcdui/game/GameCanvas.java', 'public void doSizeChanged(int w, int h) { super.sizeChanged(w, h); }',
     'public void doSizeChanged(int w, int h) { super.sizeChanged(w, h); if(buffer != null) { buffer = Image.createImage(w, h); } }')

open('src/org/recompile/freej2me/KhoUI.java', 'w').write(esc('''
package org.recompile.freej2me;

import java.awt.*;
import java.awt.event.*;
import java.util.prefs.Preferences;
import javax.swing.*;
import javax.microedition.lcdui.Displayable;
import org.recompile.mobile.Mobile;

class KhoUI
{
    private final FreeJ2ME app;
    private final JFrame main;
    private final JComponent lcd;
    private final FJGUI gui;
    private final Preferences pref = Preferences.userRoot().node("kho_game");
    private final JTextField wide = new JTextField(4), high = new JTextField(4);
    private JMenu[] advanced;
    private double zoom;
    private boolean english;
    private javax.swing.Timer timer;
    private Displayable seen;
    private int seenW, seenH;

    KhoUI(FreeJ2ME app, JFrame main, JComponent lcd, FJGUI gui)
    {
        this.app = app; this.main = main; this.lcd = lcd; this.gui = gui;
        zoom = pref.getDouble("zoom", 1.0);
        english = pref.getBoolean("english", false);
    }

    private String t(String vi, String en) { return english ? en : vi; }

    void install()
    {
        if (main.isUndecorated()) { return; }
        JMenuBar old = gui.getJMenuBar();
        advanced = new JMenu[old.getMenuCount()];
        for (int i = 0; i < advanced.length; i++) { advanced[i] = old.getMenu(i); }
        build();

        timer = new javax.swing.Timer(400, e -> fit());
        timer.setRepeats(false);
        new javax.swing.Timer(300, e -> sync()).start();
        lcd.addComponentListener(new ComponentAdapter()
        {
            public void componentResized(ComponentEvent e) { timer.restart(); }
        });
        lcd.addMouseListener(new MouseAdapter()
        {
            public void mousePressed(MouseEvent e) { app.menuOpen = false; lcd.requestFocusInWindow(); }
        });
        lcd.setPreferredSize(new Dimension(pref.getInt("panelW", 480), pref.getInt("panelH", 400)));
        main.pack();
        main.setLocationRelativeTo(null);
        timer.restart();
    }

    private JMenuItem item(JMenu menu, String text, Runnable action)
    {
        JMenuItem i = new JMenuItem(text);
        i.addActionListener(e -> { action.run(); lcd.requestFocusInWindow(); });
        menu.add(i);
        return i;
    }

    private void build()
    {
        JMenuBar bar = new JMenuBar();
        JMenu config = new JMenu(t("Cấu hình", "Settings"));
        bar.add(config);

        JMenu zooms = new JMenu(t("Phóng to", "Zoom"));
        for (double z : new double[] { 1.0, 1.5, 2.0 })
        {
            item(zooms, (zoom == z ? "* " : "") + z + "x", () -> { zoom = z; pref.putDouble("zoom", z); build(); fit(); });
        }
        config.add(zooms);

        JMenu sizes = new JMenu(t("Cỡ màn game", "Screen size"));
        for (int[] s : new int[][] { {240, 320}, {320, 240}, {480, 360}, {640, 360} })
        {
            item(sizes, s[0] + " x " + s[1], () -> window(s[0], s[1]));
        }
        config.add(sizes);
        item(config, t("Xoay dọc / ngang", "Rotate portrait / landscape"),
             () -> window((int) (lcd.getHeight() / zoom), (int) (lcd.getWidth() / zoom)));
        item(config, t("Bật / tắt gõ chữ (F2)", "Toggle typing (F2)"), () -> app.typing = !app.typing);

        JMenu more = new JMenu(t("Nâng cao", "Advanced"));
        for (JMenu m : advanced) { more.add(m); }
        config.add(more);

        JMenu language = new JMenu(t("Ngôn ngữ", "Language"));
        item(language, "Tiếng Việt", () -> setLanguage(false));
        item(language, "English", () -> setLanguage(true));
        config.add(language);
        main.setJMenuBar(bar);

        BorderLayout layout = (BorderLayout) main.getContentPane().getLayout();
        Component oldBar = layout.getLayoutComponent(BorderLayout.SOUTH);
        if (oldBar != null) { main.remove(oldBar); }
        JPanel bottom = new JPanel(new FlowLayout(FlowLayout.RIGHT, 6, 2));
        bottom.add(new JLabel(t("Màn game  Rộng", "Game screen  Width")));
        bottom.add(wide);
        bottom.add(new JLabel(t("Cao", "Height")));
        bottom.add(high);
        JButton apply = new JButton(t("Áp dụng", "Apply"));
        bottom.add(apply);
        ActionListener go = e ->
        {
            try { window(Integer.parseInt(wide.getText().trim()), Integer.parseInt(high.getText().trim())); }
            catch (NumberFormatException x) { Toolkit.getDefaultToolkit().beep(); }
            lcd.requestFocusInWindow();
        };
        apply.addActionListener(go);
        wide.addActionListener(go);
        high.addActionListener(go);
        main.add(bottom, BorderLayout.SOUTH);
        main.revalidate();
    }

    private void setLanguage(boolean en) { english = en; pref.putBoolean("english", en); build(); }

    private static int clamp(int v) { return Math.max(128, Math.min(1024, v)); }

    private void window(int w, int h)
    {
        main.setExtendedState(JFrame.NORMAL);
        lcd.setPreferredSize(new Dimension((int) (clamp(w) * zoom), (int) (clamp(h) * zoom)));
        main.pack();
        fit();
    }

    // Đổi độ phân giải game cho vừa khung cửa sổ
    private void fit()
    {
        if (!gui.hasLoadedFile() || lcd.getWidth() == 0) { return; }
        int w = clamp((int) (lcd.getWidth() / zoom)), h = clamp((int) (lcd.getHeight() / zoom));
        pref.putInt("panelW", lcd.getWidth());
        pref.putInt("panelH", lcd.getHeight());
        wide.setText("" + w);
        high.setText("" + h);
        Mobile.config.settings.put("scrwidth", "" + w);
        Mobile.config.settings.put("scrheight", "" + h);
        app.settingsChanged(false);
    }

    // Màn hình nào đang hiện mà chưa nhận cỡ mới thì báo cho nó (kể cả màn tạo trước khi đổi cỡ)
    private void sync()
    {
        if (Mobile.getDisplay() == null || wide.getText().isEmpty()) { return; }
        Displayable d = Mobile.getDisplay().getCurrent();
        int w = Mobile.lcdWidth, h = Mobile.lcdHeight;
        if (d == null || (d == seen && w == seenW && h == seenH)) { return; }
        seen = d; seenW = w; seenH = h;
        Mobile.getDisplay().postInputEvent(() -> d.newScreen(w, h));
    }
}
'''))

# Vẽ lại chắc chắn sau khi đổi cỡ (bỏ yêu cầu vẽ cũ có thể bị kẹt)
edit('src/javax/microedition/lcdui/Canvas.java', 'public void repaint() { repaint(0, 0, width, height); }', '''@Override
	public void newScreen(int w, int h)
	{
		super.newScreen(w, h);
		synchronized (paintLock) { needsRepaint = false; }
		repaint();
	}

	public void repaint() { repaint(0, 0, width, height); }''')
