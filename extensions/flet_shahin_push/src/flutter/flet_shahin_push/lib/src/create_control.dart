import 'package:flet/flet.dart';

import 'shahin_push.dart';

CreateControlFactory createControl = (CreateControlArgs args) {
  if (args.control.type == "shahin_push") {
    return ShahinPushControl(
      parent: args.parent,
      control: args.control,
      backend: args.backend,
    );
  }
  return null;
};

void ensureInitialized() {}
