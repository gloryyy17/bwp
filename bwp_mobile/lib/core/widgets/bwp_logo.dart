import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/bwp_colors.dart';

/// BWP (Buddhist Welfare Program) emblem matching the reference graphic:
/// curved protective blue-periwinkle hands cradling a 24-spoked Ashoka Chakra,
/// framed with "BUDDHIST" at upper-left and "WELFARE" at lower-right.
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
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final textColor =
        isDark ? BwpColors.darkTextPrimary : const Color(0xFF0F172A);

    if (showWordmark) {
      final markWidth = compact ? size * 1.45 : size * 1.75;
      final markHeight = compact ? size : size * 1.1;
      return Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          SizedBox(
            width: markWidth,
            height: markHeight,
            child: CustomPaint(
              painter: _BwpHandsChakraPainter(
                deepIndigo:
                    isDark ? BwpColors.cobaltLight : const Color(0xFF1B247A),
                midPeriwinkle:
                    isDark ? const Color(0xFF818CF8) : const Color(0xFF6B77D8),
                softLavender:
                    isDark ? const Color(0xFFC7D2FE) : const Color(0xFFB4BDF5),
                textColor: textColor,
                includeBannerLabels: !compact,
              ),
            ),
          ),
          SizedBox(width: compact ? 8 : 12),
          Flexible(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'BWP',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: compact ? 15.5 : 18,
                    fontWeight: FontWeight.w600,
                    letterSpacing: 0.6,
                    color: textColor,
                  ),
                ),
                Text(
                  'Buddhist Welfare Program',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: compact ? 10.5 : 11.5,
                    fontWeight: FontWeight.w500,
                    color: isDark
                        ? BwpColors.darkTextSecondary
                        : BwpColors.royalBlue,
                  ),
                ),
              ],
            ),
          ),
        ],
      );
    }

    // Full standalone reference logo with "BUDDHIST" & "WELFARE" typography
    final width = size * 2.55;
    final height = size * 1.25;
    return SizedBox(
      width: width,
      height: height,
      child: CustomPaint(
        painter: _BwpHandsChakraPainter(
          deepIndigo:
              isDark ? BwpColors.cobaltLight : const Color(0xFF1B247A),
          midPeriwinkle:
              isDark ? const Color(0xFF818CF8) : const Color(0xFF6B77D8),
          softLavender:
              isDark ? const Color(0xFFC7D2FE) : const Color(0xFFB4BDF5),
          textColor: textColor,
          includeBannerLabels: true,
        ),
      ),
    );
  }
}

class _BwpHandsChakraPainter extends CustomPainter {
  _BwpHandsChakraPainter({
    required this.deepIndigo,
    required this.midPeriwinkle,
    required this.softLavender,
    required this.textColor,
    required this.includeBannerLabels,
  });

  final Color deepIndigo;
  final Color midPeriwinkle;
  final Color softLavender;
  final Color textColor;
  final bool includeBannerLabels;

  @override
  void paint(Canvas canvas, Size size) {
    final cx = size.width * 0.50;
    final cy = size.height * 0.50;
    final wheelRadius = math.min(size.width * 0.145, size.height * 0.30);
    final center = Offset(cx, cy);

    // Subtle soft aura behind chakra
    final glowPaint = Paint()
      ..color = softLavender.withValues(alpha: 0.25)
      ..style = PaintingStyle.fill;
    canvas.drawCircle(center, wheelRadius * 1.18, glowPaint);

    // Top-right curving hand cradling the Chakra
    final topHandPath = Path()
      ..moveTo(cx - wheelRadius * 0.28, cy - wheelRadius * 0.86)
      ..cubicTo(
        cx + wheelRadius * 0.25,
        cy - wheelRadius * 1.78,
        cx + wheelRadius * 1.18,
        cy - wheelRadius * 1.48,
        cx + wheelRadius * 1.65,
        cy - wheelRadius * 0.55,
      )
      ..cubicTo(
        cx + wheelRadius * 2.02,
        cy + wheelRadius * 0.12,
        cx + wheelRadius * 2.60,
        cy + wheelRadius * 0.36,
        cx + wheelRadius * 3.12,
        cy + wheelRadius * 0.38,
      )
      ..cubicTo(
        cx + wheelRadius * 2.35,
        cy + wheelRadius * 0.62,
        cx + wheelRadius * 1.62,
        cy + wheelRadius * 0.45,
        cx + wheelRadius * 1.18,
        cy - wheelRadius * 0.10,
      )
      ..cubicTo(
        cx + wheelRadius * 0.85,
        cy - wheelRadius * 0.54,
        cx + wheelRadius * 0.48,
        cy - wheelRadius * 0.92,
        cx - wheelRadius * 0.28,
        cy - wheelRadius * 0.86,
      )
      ..close();

    final topHandPaint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [softLavender, midPeriwinkle, deepIndigo],
      ).createShader(topHandPath.getBounds());
    canvas.drawPath(topHandPath, topHandPaint);

    // Secondary inner fold of top hand
    final topFoldPath = Path()
      ..moveTo(cx + wheelRadius * 0.48, cy - wheelRadius * 1.05)
      ..cubicTo(
        cx + wheelRadius * 1.05,
        cy - wheelRadius * 0.88,
        cx + wheelRadius * 1.38,
        cy - wheelRadius * 0.25,
        cx + wheelRadius * 1.62,
        cy + wheelRadius * 0.18,
      )
      ..cubicTo(
        cx + wheelRadius * 1.25,
        cy + wheelRadius * 0.08,
        cx + wheelRadius * 0.88,
        cy - wheelRadius * 0.50,
        cx + wheelRadius * 0.48,
        cy - wheelRadius * 1.05,
      )
      ..close();
    canvas.drawPath(
      topFoldPath,
      Paint()..color = softLavender.withValues(alpha: 0.72),
    );

    // Bottom-left curving hand cradling the Chakra
    final bottomHandPath = Path()
      ..moveTo(cx + wheelRadius * 0.28, cy + wheelRadius * 0.86)
      ..cubicTo(
        cx - wheelRadius * 0.25,
        cy + wheelRadius * 1.78,
        cx - wheelRadius * 1.18,
        cy + wheelRadius * 1.48,
        cx - wheelRadius * 1.65,
        cy + wheelRadius * 0.55,
      )
      ..cubicTo(
        cx - wheelRadius * 2.02,
        cy - wheelRadius * 0.12,
        cx - wheelRadius * 2.60,
        cy - wheelRadius * 0.36,
        cx - wheelRadius * 3.12,
        cy - wheelRadius * 0.38,
      )
      ..cubicTo(
        cx - wheelRadius * 2.35,
        cy - wheelRadius * 0.62,
        cx - wheelRadius * 1.62,
        cy - wheelRadius * 0.45,
        cx - wheelRadius * 1.18,
        cy + wheelRadius * 0.10,
      )
      ..cubicTo(
        cx - wheelRadius * 0.85,
        cy + wheelRadius * 0.54,
        cx - wheelRadius * 0.48,
        cy + wheelRadius * 0.92,
        cx + wheelRadius * 0.28,
        cy + wheelRadius * 0.86,
      )
      ..close();

    final bottomHandPaint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.bottomRight,
        end: Alignment.topLeft,
        colors: [softLavender, midPeriwinkle, deepIndigo],
      ).createShader(bottomHandPath.getBounds());
    canvas.drawPath(bottomHandPath, bottomHandPaint);

    // Secondary inner fold of bottom hand
    final bottomFoldPath = Path()
      ..moveTo(cx - wheelRadius * 0.48, cy + wheelRadius * 1.05)
      ..cubicTo(
        cx - wheelRadius * 1.05,
        cy + wheelRadius * 0.88,
        cx - wheelRadius * 1.38,
        cy + wheelRadius * 0.25,
        cx - wheelRadius * 1.62,
        cy - wheelRadius * 0.18,
      )
      ..cubicTo(
        cx - wheelRadius * 1.25,
        cy - wheelRadius * 0.08,
        cx - wheelRadius * 0.88,
        cy + wheelRadius * 0.50,
        cx - wheelRadius * 0.48,
        cy + wheelRadius * 1.05,
      )
      ..close();
    canvas.drawPath(
      bottomFoldPath,
      Paint()..color = softLavender.withValues(alpha: 0.72),
    );

    // Center 24-spoked Ashoka Chakra
    final rimPaint = Paint()
      ..color = deepIndigo
      ..style = PaintingStyle.stroke
      ..strokeWidth = math.max(1.6, wheelRadius * 0.12);
    canvas.drawCircle(center, wheelRadius, rimPaint);

    final innerRimPaint = Paint()
      ..color = deepIndigo.withValues(alpha: 0.35)
      ..style = PaintingStyle.stroke
      ..strokeWidth = math.max(0.8, wheelRadius * 0.045);
    canvas.drawCircle(center, wheelRadius * 0.88, innerRimPaint);

    final spokePaint = Paint()
      ..color = deepIndigo
      ..strokeWidth = math.max(0.9, wheelRadius * 0.048)
      ..strokeCap = StrokeCap.round;
    final dotPaint = Paint()..color = deepIndigo;

    const spokes = 24;
    for (var i = 0; i < spokes; i++) {
      final angle = (2 * math.pi / spokes) * i;
      final end = Offset(
        cx + wheelRadius * 0.92 * math.cos(angle),
        cy + wheelRadius * 0.92 * math.sin(angle),
      );
      canvas.drawLine(center, end, spokePaint);

      final halfAngle = angle + (math.pi / spokes);
      final dotCenter = Offset(
        cx + wheelRadius * 0.89 * math.cos(halfAngle),
        cy + wheelRadius * 0.89 * math.sin(halfAngle),
      );
      canvas.drawCircle(dotCenter, math.max(0.7, wheelRadius * 0.036), dotPaint);
    }

    canvas.drawCircle(
      center,
      wheelRadius * 0.17,
      Paint()..color = deepIndigo,
    );

    if (includeBannerLabels) {
      final labelSize = math.max(8.5, size.height * 0.145);
      final buddhistTp = TextPainter(
        text: TextSpan(
          text: 'BUDDHIST',
          style: TextStyle(
            color: textColor,
            fontSize: labelSize,
            fontWeight: FontWeight.w600,
            letterSpacing: 0.4,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      buddhistTp.paint(
        canvas,
        Offset(
          math.max(0, cx - wheelRadius * 3.05),
          math.max(0, cy - wheelRadius * 1.48),
        ),
      );

      final welfareTp = TextPainter(
        text: TextSpan(
          text: 'WELFARE',
          style: TextStyle(
            color: textColor,
            fontSize: labelSize,
            fontWeight: FontWeight.w600,
            letterSpacing: 0.4,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      welfareTp.paint(
        canvas,
        Offset(
          math.min(size.width - welfareTp.width, cx + wheelRadius * 0.92),
          math.min(size.height - welfareTp.height, cy + wheelRadius * 0.86),
        ),
      );
    }
  }

  @override
  bool shouldRepaint(covariant _BwpHandsChakraPainter oldDelegate) =>
      oldDelegate.deepIndigo != deepIndigo ||
      oldDelegate.textColor != textColor ||
      oldDelegate.includeBannerLabels != includeBannerLabels;
}
