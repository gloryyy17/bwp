import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/bwp_colors.dart';

/// Original vector emblem for the Buddhist Welfare Program (BWP):
/// an 8-spoked Dharmachakra wheel nestled inside a radiant lotus halo.
class BwpLogo extends StatelessWidget {
  const BwpLogo({
    super.key,
    this.size = 56,
    this.showWordmark = false,
    this.compact = false,
  });

  final double size;
  final bool showWordmark;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final mark = SizedBox(
      width: size,
      height: size,
      child: CustomPaint(
        painter: _BwpEmblemPainter(
          primaryColor: BwpColors.saffron,
          maroonColor: BwpColors.sanghaMaroon,
          tealColor: BwpColors.bodhiTeal,
          goldHighlight: BwpColors.saffronLight,
        ),
      ),
    );

    if (!showWordmark) {
      return mark;
    }

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        mark,
        SizedBox(width: compact ? 10 : 14),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'BWP',
              style: TextStyle(
                fontSize: compact ? 18 : 22,
                fontWeight: FontWeight.w900,
                letterSpacing: 1.2,
                color: scheme.onSurface,
              ),
            ),
            Text(
              'Buddhist Welfare Program',
              style: TextStyle(
                fontSize: compact ? 11 : 12.5,
                fontWeight: FontWeight.w600,
                color: scheme.onSurfaceVariant,
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _BwpEmblemPainter extends CustomPainter {
  _BwpEmblemPainter({
    required this.primaryColor,
    required this.maroonColor,
    required this.tealColor,
    required this.goldHighlight,
  });

  final Color primaryColor;
  final Color maroonColor;
  final Color tealColor;
  final Color goldHighlight;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = math.min(size.width, size.height) / 2;

    // Rounded Sangha Maroon medallion backdrop
    final bgPaint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [maroonColor, const Color(0xFF47111F)],
      ).createShader(Rect.fromCircle(center: center, radius: radius));
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromLTWH(0, 0, size.width, size.height),
        Radius.circular(radius * 0.56),
      ),
      bgPaint,
    );

    // Outer Dharmachakra ring
    final wheelRadius = radius * 0.62;
    final ringPaint = Paint()
      ..color = goldHighlight
      ..style = PaintingStyle.stroke
      ..strokeWidth = math.max(2.0, radius * 0.09);
    canvas.drawCircle(center, wheelRadius, ringPaint);

    // 8 Noble Path spokes + rim finials
    final spokePaint = Paint()
      ..color = goldHighlight.withValues(alpha: 0.92)
      ..strokeWidth = math.max(1.4, radius * 0.055)
      ..strokeCap = StrokeCap.round;

    final finialPaint = Paint()..color = primaryColor;
    for (var i = 0; i < 8; i++) {
      final angle = (i * math.pi) / 4;
      final outer = Offset(
        center.dx + math.cos(angle) * wheelRadius,
        center.dy + math.sin(angle) * wheelRadius,
      );
      final finial = Offset(
        center.dx + math.cos(angle) * (wheelRadius + radius * 0.11),
        center.dy + math.sin(angle) * (wheelRadius + radius * 0.11),
      );
      canvas.drawLine(center, outer, spokePaint);
      canvas.drawCircle(finial, math.max(1.6, radius * 0.055), finialPaint);
    }

    // Stylized 3-petal Lotus base in Bodhi Teal & Ivory
    final lotusPath = Path()
      ..moveTo(center.dx - radius * 0.36, center.dy + radius * 0.34)
      ..quadraticBezierTo(
        center.dx,
        center.dy + radius * 0.58,
        center.dx + radius * 0.36,
        center.dy + radius * 0.34,
      )
      ..quadraticBezierTo(
        center.dx,
        center.dy + radius * 0.24,
        center.dx - radius * 0.36,
        center.dy + radius * 0.34,
      )
      ..close();
    canvas.drawPath(lotusPath, Paint()..color = tealColor);

    // Inner glowing hub
    canvas.drawCircle(center, radius * 0.19, Paint()..color = const Color(0xFFFAF7F2));
    canvas.drawCircle(center, radius * 0.10, Paint()..color = primaryColor);
  }

  @override
  bool shouldRepaint(covariant _BwpEmblemPainter oldDelegate) =>
      oldDelegate.primaryColor != primaryColor ||
      oldDelegate.maroonColor != maroonColor ||
      oldDelegate.tealColor != tealColor;
}
