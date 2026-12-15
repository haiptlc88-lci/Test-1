import 'dart:convert';
import 'dart:io';
import 'package:desktop_drop/desktop_drop.dart';
import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';

void main() => runApp(MaterialApp(
      title: 'Kho Game Java',
      debugShowCheckedModeBanner: false,
      // Màu xanh rêu như màn hình điện thoại đời cũ
      theme: ThemeData(colorSchemeSeed: const Color(0xFF5B7F3A)),
      home: const Library(),
    ));

class Library extends StatefulWidget {
  const Library({super.key});
  @override
  State<Library> createState() => _LibraryState();
}

class _LibraryState extends State<Library> {
  List<String> games = [];
  String? core; // đường dẫn tới file FreeJ2ME .jar
  String query = '';
  late Directory home;
  bool ready = false;

  String nameOf(String path) => path.split(Platform.pathSeparator).last;
  File get settings => File('${home.path}/settings.json');

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    home = await getApplicationSupportDirectory();
    await Directory('${home.path}/games').create(recursive: true);
    try {
      if (await settings.exists()) {
        core = jsonDecode(await settings.readAsString())['core'];
      }
    } catch (_) {
      message('Không đọc được cài đặt, hãy chọn lại lõi giả lập.');
    }
    // Ưu tiên lõi được đóng gói sẵn cạnh file .exe
    final bundled = File(
        '${File(Platform.resolvedExecutable).parent.path}/core/freej2me_plus.jar');
    if (bundled.existsSync()) core = bundled.path;
    refresh();
  }

  void refresh() {
    games = Directory('${home.path}/games')
        .listSync()
        .map((f) => f.path)
        .where((p) => p.toLowerCase().endsWith('.jar'))
        .toList()
      ..sort();
    setState(() => ready = true);
  }

  void message(String text) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(text)));
  }

  static const jarType = XTypeGroup(label: 'File .jar', extensions: ['jar']);

  Future<void> pickCore() async {
    final file = await openFile(acceptedTypeGroups: [jarType]);
    if (file == null) return;
    await settings.writeAsString(jsonEncode({'core': file.path}));
    setState(() => core = file.path);
    message('Đã chọn lõi giả lập.');
  }

  Future<void> addGames() async {
    final files = await openFiles(acceptedTypeGroups: [jarType]);
    await importGames([for (final f in files) f.path]);
  }

  // Dùng chung cho nút "Thêm game" và kéo thả
  Future<void> importGames(List<String> paths) async {
    final jars = paths.where((p) => p.toLowerCase().endsWith('.jar'));
    if (paths.isNotEmpty && jars.isEmpty) {
      message('Chỉ thêm được file .jar. Nếu là file .zip, hãy giải nén trước.');
    }
    for (final path in jars) {
      try {
        await File(path).copy('${home.path}/games/${nameOf(path)}');
      } catch (_) {
        message('Không thêm được ${nameOf(path)}.');
      }
    }
    refresh();
  }

  // Kéo đúng 1 game thì chạy luôn
  Future<void> dropGames(List<String> paths) async {
    await importGames(paths);
    if (paths.length != 1) return;
    final copy = '${home.path}/games/${nameOf(paths.first)}';
    if (copy.toLowerCase().endsWith('.jar') && File(copy).existsSync()) {
      await play(copy);
    }
  }

  Future<void> play(String game) async {
    if (core == null || !File(core!).existsSync()) {
      message('Hãy chọn lõi giả lập (nút bánh răng) trước.');
      return;
    }
    try {
      // Game được lưu tiến trình ngay trong thư mục "home"
      // Dùng Java đóng sẵn cạnh file .exe, không có thì dùng Java trên máy
      final java = File(
          '${File(Platform.resolvedExecutable).parent.path}/jre/bin/javaw.exe');
      await Process.start(
        java.existsSync() ? java.path : 'javaw',
        [
          '-Dfile.encoding=ISO_8859_1',
          '-jar',
          core!,
          Uri.file(game).toString()
        ],
        workingDirectory: home.path,
        mode: ProcessStartMode.detached,
      );
    } on ProcessException {
      message('Không tìm thấy Java. Hãy cài Java rồi mở lại app.');
    }
  }

  Future<void> remove(String game) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text('Xóa ${nameOf(game)}?'),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: const Text('Giữ lại')),
          FilledButton(
              onPressed: () => Navigator.pop(c, true),
              child: const Text('Xóa')),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await File(game).delete();
    } catch (_) {
      message('Không xóa được. Hãy đóng game rồi thử lại.');
    }
    refresh();
  }

  @override
  Widget build(BuildContext context) {
    final shown = games
        .where((g) => nameOf(g).toLowerCase().contains(query.toLowerCase()))
        .toList();
    return DropTarget(
      onDragDone: (drop) {
        if (ready) dropGames([for (final f in drop.files) f.path]);
      },
      child: Scaffold(
      appBar: AppBar(
        title: const Text('Kho Game Java'),
        actions: [
          IconButton(
              tooltip: 'Chọn lõi giả lập',
              onPressed: ready ? pickCore : null,
              icon: const Icon(Icons.settings)),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: ready ? addGames : null,
        icon: const Icon(Icons.add),
        label: const Text('Thêm game'),
      ),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: TextField(
            decoration: const InputDecoration(
                prefixIcon: Icon(Icons.search), hintText: 'Tìm game'),
            onChanged: (v) => setState(() => query = v),
          ),
        ),
        Expanded(
          child: shown.isEmpty
              ? Center(
                  child: Text(games.isEmpty
                      ? 'Chưa có game. Kéo file .jar vào đây hoặc bấm "Thêm game".'
                      : 'Không có game nào khớp.'))
              : ListView(children: [
                  for (final g in shown)
                    ListTile(
                      leading: const Icon(Icons.sports_esports),
                      title: Text(nameOf(g)),
                      onTap: () => play(g),
                      trailing: IconButton(
                          tooltip: 'Xóa',
                          onPressed: () => remove(g),
                          icon: const Icon(Icons.delete_outline)),
                    ),
                ]),
        ),
      ]),
    ),
    );
  }
}
