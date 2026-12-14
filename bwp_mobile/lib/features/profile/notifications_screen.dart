import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/widgets/bwp_widgets.dart';

class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final items = controller.notifications;

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.notifications),
        actions: [
          if (items.isNotEmpty)
            TextButton(
              onPressed: controller.markAllNotificationsRead,
              child: const Text('Mark All Read'),
            ),
        ],
      ),
      body: items.isEmpty
          ? const BwpEmptyState(
              icon: Icons.notifications_none_rounded,
              title: 'All caught up',
              subtitle:
                  'Updates on KYC review, payment verification, and recurring seva mandates appear here.',
            )
          : ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: items.length,
              separatorBuilder: (_, __) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                final item = items[index];
                return Card(
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: item.isRead
                          ? Theme.of(context).colorScheme.surfaceContainerHighest
                          : BwpColors.saffronSoft,
                      child: Icon(
                        Icons.notifications_active_outlined,
                        color: item.isRead
                            ? Theme.of(context).colorScheme.onSurfaceVariant
                            : BwpColors.saffron,
                      ),
                    ),
                    title: Text(
                      item.title,
                      style: TextStyle(
                        fontWeight:
                            item.isRead ? FontWeight.w600 : FontWeight.w800,
                      ),
                    ),
                    subtitle: Text(
                      '${item.body}\n${item.timestamp.toLocal().toString().substring(0, 16)}',
                    ),
                    isThreeLine: true,
                  ),
                );
              },
            ),
    );
  }
}
