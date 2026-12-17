import 'dart:io';

import 'package:archive/archive_io.dart';
import 'package:wren/common/release_asset.dart';

import 'context.dart';
import 'steps.dart';

String windowsBundlePath(PackageContext context) {
  final flutterArch = context.arch == ReleaseArch.arm64 ? 'arm64' : 'x64';
  return context.path('build/windows/$flutterArch/runner/Release');
}

TargetPlan planZip(PackageContext context) {
  final name = context.assetName(
    context.arch,
    'zip',
    form: ReleaseForm.portable,
  );
  final bundle = windowsBundlePath(context);
  return TargetPlan(
    steps: [
      Task(
        'zip the contents of $bundle into ${context.outputPath(name)}',
        () async {
          final encoder = ZipFileEncoder();
          await encoder.zipDirectory(
            Directory(bundle),
            filename: context.outputPath(name),
          );
        },
      ),
    ],
    artifacts: [
      PlannedArtifact(
        name: name,
        arch: context.arch,
        form: ReleaseForm.portable,
      ),
    ],
  );
}
