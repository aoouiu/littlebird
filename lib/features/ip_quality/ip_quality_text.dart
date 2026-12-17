import 'package:wren/providers/config.dart';
import 'package:wren/ui/ui.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class IpQualityText extends ConsumerWidget {
  const IpQualityText({super.key, required this.ip, this.style});

  final String ip;
  final TextStyle? style;

  static const mask = '•••••';

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final hideIp = ref.watch(
      appSettingProvider.select((state) => state.hideIp),
    );
    final shownIp = hideIp ? mask : ip;
    return Tooltip(
      preferBelow: false,
      message: shownIp,
      child: Text(
        shownIp,
        style: style,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
      ),
    );
  }
}
