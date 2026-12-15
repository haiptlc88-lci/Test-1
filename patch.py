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
