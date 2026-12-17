import 'package:package_info_plus/package_info_plus.dart';

import 'constant.dart';

extension PackageInfoExtension on PackageInfo {
  /// The default subscription and provider User-Agent. A server that answers
  /// it with a bare link list instead of a Clash config needs a client UA,
  /// picked under Settings → User-Agent.
  String get ua => browserUa;
}

const releaseNotesBeginMarker = '<!-- wren:changelog:begin -->';
const releaseNotesEndMarker = '<!-- wren:changelog:end -->';

List<String> parseReleaseBody(String? body) {
  if (body == null) return [];
  final regex = RegExp(r'^[ \t]*-[ \t]+(.*)$', multiLine: true);
  return regex
      .allMatches(scopeReleaseNotes(body))
      .map((match) => match.group(1)?.trim() ?? '')
      .where((item) => item.isNotEmpty)
      .toList();
}

String scopeReleaseNotes(String body) {
  final begin = body.indexOf(releaseNotesBeginMarker);
  if (begin < 0) return body;
  final start = begin + releaseNotesBeginMarker.length;
  final end = body.indexOf(releaseNotesEndMarker, start);
  return end < 0 ? body.substring(start) : body.substring(start, end);
}
