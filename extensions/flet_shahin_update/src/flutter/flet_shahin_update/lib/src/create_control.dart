import 'package:flet/flet.dart';
import 'update_control.dart';

CreateControlFactory createControl = (CreateControlArgs args) {
  if (args.control.type == "shahin_update") {
    return ShahinUpdateControl(
      parent: args.parent,
      control: args.control,
      children: args.children,
      backend: args.backend,
    );
  }
  return null;
};


bool _initialized = false;

void ensureInitialized() {
  _initialized = true;
}
