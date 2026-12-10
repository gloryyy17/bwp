import 'package:flutter/material.dart';

import '../../../core/l10n/app_localizations.dart';
import '../../../core/models/domain_models.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/bwp_widgets.dart';
import '../../causes/widgets/cause_card.dart';
import '../shell_controller.dart';

class CausesTab extends StatefulWidget {
  const CausesTab({
    super.key,
    required this.controller,
    required this.onOpenCauseDetail,
  });

  final BwpShellController controller;
  final ValueChanged<CauseItem> onOpenCauseDetail;

  @override
  State<CausesTab> createState() => _CausesTabState();
}

class _CausesTabState extends State<CausesTab> {
  final TextEditingController _searchController = TextEditingController();
  bool _activeOnly = false;

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final allCauses = widget.controller.causes;
    final selectedCategory = widget.controller.selectedCategoryFilter;
    final categories = allCauses.map((c) => c.category).toSet().toList();
    if (selectedCategory != null && !categories.contains(selectedCategory)) {
      categories.insert(0, selectedCategory);
    }

    final query = _searchController.text.trim().toLowerCase();
    final filtered = allCauses.where((cause) {
      if (selectedCategory != null && cause.category != selectedCategory) {
        return false;
      }
      if (_activeOnly && cause.status != CauseStatus.active) {
        return false;
      }
      if (query.isNotEmpty) {
        final haystack =
            '${cause.title} ${cause.description} ${cause.category}'.toLowerCase();
        if (!haystack.contains(query)) return false;
      }
      return true;
    }).toList();

    return RefreshIndicator(
      onRefresh: widget.controller.loadInitialData,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          Text(
            l10n.causesTitle,
            style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.w800,
                ),
          ),
          const SizedBox(height: 4),
          Text(
            l10n.causesSubtitle,
            style: const TextStyle(
              fontSize: 13.5,
              color: BwpColors.textSecondary,
            ),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _searchController,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(
              hintText: l10n.searchCausesHint,
              prefixIcon: const Icon(Icons.search_rounded),
              suffixIcon: query.isNotEmpty
                  ? IconButton(
                      icon: const Icon(Icons.clear_rounded),
                      onPressed: () {
                        _searchController.clear();
                        setState(() {});
                      },
                    )
                  : null,
            ),
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              FilterChip(
                label: Text(l10n.viewAll),
                selected: selectedCategory == null,
                onSelected: (_) => widget.controller.setCategoryFilter(null),
              ),
              FilterChip(
                label: Text(l10n.activeOnlyFilter),
                selected: _activeOnly,
                onSelected: (value) => setState(() => _activeOnly = value),
              ),
              ...categories.map(
                (category) => FilterChip(
                  label: Text(category),
                  selected: selectedCategory == category,
                  onSelected: (_) => widget.controller.setCategoryFilter(
                    selectedCategory == category ? null : category,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          if (widget.controller.isLoading && allCauses.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 32),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (filtered.isEmpty)
            BwpStateCard(
              icon: Icons.category_outlined,
              title: l10n.noCausesAvailable,
              subtitle: widget.controller.errorMessage ?? l10n.causesSubtitle,
              actionLabel: l10n.refresh,
              onAction: () {
                widget.controller.setCategoryFilter(null);
                _searchController.clear();
                setState(() => _activeOnly = false);
                widget.controller.loadInitialData();
              },
            )
          else
            ...filtered.map(
              (cause) => Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: CauseCard(
                  cause: cause,
                  onTapDetails: () => widget.onOpenCauseDetail(cause),
                  onDonate: () => widget.controller.startDonationForCause(cause),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
