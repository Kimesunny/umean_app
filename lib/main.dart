import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() {
  runApp(const UMeanApp());
}

class UMeanApp extends StatelessWidget {
  const UMeanApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'uMean',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(useMaterial3: true, colorSchemeSeed: Colors.deepPurple),
      home: const HomePage(),
    );
  }
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  final List<String> mbtis = [
    'INTJ',
    'INTP',
    'ENTJ',
    'ENTP',
    'INFJ',
    'INFP',
    'ENFJ',
    'ENFP',
    'ISTJ',
    'ISFJ',
    'ESTJ',
    'ESFJ',
    'ISTP',
    'ISFP',
    'ESTP',
    'ESFP',
  ];

  final List<String> situations = ['썸', '연애중', '서운할때', '싸움직전', '재회고민중'];

  final List<String> questions = [
    '뭐해',
    '연락할게',
    '달을보고네생각이났어',
    '배고프다',
    '생각좀해볼게',
    '너같은사람처음이야',
    '내가문제인거같아',
    '지금은혼자가편해',
    '너왜애인없어',
    '나질투안해',
    '그냥다귀찮아',
    '넌너무좋은사람이야',
  ];

  String selectedMbti = 'ENTJ';
  String selectedSituation = '썸';
  String selectedQuestion = '뭐해';

  bool loading = false;
  String? error;
  Map<String, dynamic>? result;

  Future<void> askApi() async {
    setState(() {
      loading = true;
      error = null;
      result = null;
    });

    try {
      final uri = Uri.https('umean-app.onrender.com', '/ask', {
        'q': selectedQuestion,
        'their': selectedMbti,
        'situation': selectedSituation,
      });

      final response = await http.get(uri);

      if (response.statusCode != 200) {
        throw Exception('서버 오류: ${response.statusCode}');
      }

      final decoded = jsonDecode(utf8.decode(response.bodyBytes));

      if (decoded is! Map<String, dynamic>) {
        throw Exception('응답 형식 오류');
      }

      setState(() {
        result = decoded;
      });
    } catch (e) {
      setState(() {
        error = 'API 연결 실패: $e';
      });
    } finally {
      setState(() {
        loading = false;
      });
    }
  }

  Widget dropdownBox({
    required String label,
    required String value,
    required List<String> items,
    required void Function(String?) onChanged,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontWeight: FontWeight.bold)),
        const SizedBox(height: 6),
        DropdownButtonFormField<String>(
          value: value,
          isExpanded: true,
          decoration: const InputDecoration(border: OutlineInputBorder()),
          items: items
              .map(
                (item) =>
                    DropdownMenuItem<String>(value: item, child: Text(item)),
              )
              .toList(),
          onChanged: loading ? null : onChanged,
        ),
      ],
    );
  }

  Widget resultCard() {
    if (loading) {
      return const Center(child: CircularProgressIndicator());
    }

    if (error != null) {
      return Card(
        color: Colors.red.shade50,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Text(error!, style: const TextStyle(color: Colors.red)),
        ),
      );
    }

    if (result == null) {
      return const Text('선택하고 해석하기 버튼 눌러봐.');
    }

    if (result!['ok'] != true) {
      return Card(
        color: Colors.orange.shade50,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Text(result!['error']?.toString() ?? '알 수 없는 오류'),
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Text(
              '${result!['their']} · ${result!['situation']} · "${result!['q']}"',
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
          ),
        ),
        const SizedBox(height: 12),
        infoCard('해석', result!['meaning']),
        infoCard('추천 답장', result!['reply']),
        infoCard('피해야 할 답장', result!['avoid']),
        infoCard('MBTI 성향', result!['mbtiStyle']),
        infoCard('이 유형이 좋아하는 칭찬', result!['favoritePraise']),
        infoCard('왜 좋아하냐면', result!['praiseReason']),
        infoCard('의외로 싫어하는 칭찬', result!['hatePraise']),
      ],
    );
  }

  Widget infoCard(String title, dynamic content) {
    final text = content?.toString().trim();

    if (text == null || text.isEmpty) {
      return const SizedBox.shrink();
    }

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            Text(text, style: const TextStyle(fontSize: 16, height: 1.4)),
          ],
        ),
      ),
    );
  }

  @override
  void initState() {
    super.initState();
    askApi();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('uMean'), centerTitle: true),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 650),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  '상대 말의 진짜 뜻 해석기',
                  style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 8),
                const Text(
                  '상대의 MBTI와 상황을 고르면 말의 뉘앙스를 해석해줘.',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 15, color: Colors.black54),
                ),
                const SizedBox(height: 24),
                dropdownBox(
                  label: '상대 MBTI',
                  value: selectedMbti,
                  items: mbtis,
                  onChanged: (value) {
                    if (value == null) return;
                    setState(() => selectedMbti = value);
                  },
                ),
                const SizedBox(height: 16),
                dropdownBox(
                  label: '상황',
                  value: selectedSituation,
                  items: situations,
                  onChanged: (value) {
                    if (value == null) return;
                    setState(() => selectedSituation = value);
                  },
                ),
                const SizedBox(height: 16),
                dropdownBox(
                  label: '상대가 한 말',
                  value: selectedQuestion,
                  items: questions,
                  onChanged: (value) {
                    if (value == null) return;
                    setState(() => selectedQuestion = value);
                  },
                ),
                const SizedBox(height: 20),
                FilledButton(
                  onPressed: loading ? null : askApi,
                  child: const Padding(
                    padding: EdgeInsets.all(14),
                    child: Text('해석하기', style: TextStyle(fontSize: 18)),
                  ),
                ),
                const SizedBox(height: 28),
                resultCard(),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
