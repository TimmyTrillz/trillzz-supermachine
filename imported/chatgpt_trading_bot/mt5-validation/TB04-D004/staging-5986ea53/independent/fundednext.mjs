import { readFileSync } from 'node:fs';
import { brokerClock, integer } from './account.mjs';

const official = JSON.parse(readFileSync(new URL('./fundednext-stellar-lite-2026-12-12.json', import.meta.url)));
const parseDate = (value) => {
  if (!/^\d{4}-\d\d-\d\d$/.test(value ?? '') ||
      !Number.isFinite(Date.parse(value)) || new Date(value).toISOString().slice(0, 10) !== value) {
    throw new Error('A verified purchase or reset date in YYYY-MM-DD is required');
  }
  return value;
};

export function stellarLite({
  purchaseOrResetDate, phase, initialBalanceCents, eaEntitlement, maxLossAddOn,
  payoutOption, safetyBufferCents = 0, clockSchedule,
}) {
  const cohort = official.cohorts[parseDate(purchaseOrResetDate) < official.cohortCutoff ? 'legacy' : 'current'];
  if (!Object.hasOwn(official.phaseTargetBps, phase) || !['standard', 'profitableDays', 'onDemand'].includes(payoutOption) ||
      typeof eaEntitlement !== 'boolean' || typeof maxLossAddOn !== 'boolean') {
    throw new Error('Verify phase, payout option and account entitlements');
  }
  integer(initialBalanceCents, 'initial balance', 1);
  integer(safetyBufferCents, 'internal safety buffer', 0);
  const money = (bps) => Number(BigInt(initialBalanceCents) * BigInt(bps) / BigInt(official.denominator));
  const dailyLossCents = money(official.dailyLossBps);
  const maximumLossCents = money(maxLossAddOn ? official.maximumLossAddOnBps : official.maximumLossBps);
  if (safetyBufferCents >= dailyLossCents) throw new Error('Safety buffer consumes daily limit');
  if (clockSchedule && (!Array.isArray(clockSchedule.offsets) || clockSchedule.offsets.some(({ minutes }) =>
    ![official.serverClock.standardOffsetMinutes, official.serverClock.dstOffsetMinutes].includes(minutes)))) {
    throw new Error('Clock schedule does not match published server offsets');
  }
  const clock = clockSchedule && brokerClock({ ...clockSchedule, resetMinute: official.serverClock.resetMinute });
  const absoluteFloorCents = initialBalanceCents - maximumLossCents;
  const phaseTargetCents = money(official.phaseTargetBps[phase]);
  const tradingDays = phase === 'funded' ? 0 : cohort.tradingDays;
  const payout = payoutOption === 'standard' ? {
    option: payoutOption, firstCycle: cohort.firstCycle, laterCycle: cohort.laterCycle, unit: cohort.cycleUnit,
  } : payoutOption === 'profitableDays' ? {
    option: payoutOption, days: official.reward.profitableDays.days,
    minimumDayCents: money(official.reward.profitableDays.minimumDayBps),
  } : {
    option: payoutOption, growthCents: money(official.reward.onDemand.growthBps),
    maximumBestDayShareBps: official.reward.onDemand.maximumBestDayShareBps,
  };
  return {
    version: official.version,
    phase, clock, dailyLossCents, maximumLossCents, absoluteFloorCents,
    eaEligible: eaEntitlement && initialBalanceCents < 5_000_000,
    phaseTargetCents, tradingDays,
    quickStrike: { ...official.quickStrike },
    fundedMaximumRiskCents: phase === 'funded' ? money(official.fundedRiskBps) : null,
    payout,
    lossStatus(account) {
      for (const field of ['balanceCents', 'equityCents', 'dailyNetCents', 'cashCents']) integer(account[field], field);
      if (account.cashCents !== 0 || integer(account.cashEvents ?? 0, 'cash-event count', 0) > 0) {
        // Deposits/withdrawals may reset or alter an account profile. The public
        // challenge loss formula does not authorize an automatic adjustment.
        return { status: 'manual-review', reason: 'non-trading cash movement' };
      }
      const dailyHeadroomCents = account.dailyNetCents + dailyLossCents;
      const absoluteHeadroomCents = Math.min(account.balanceCents, account.equityCents) - absoluteFloorCents;
      const headroomCents = Math.min(dailyHeadroomCents, absoluteHeadroomCents);
      const status = headroomCents < 0 ? 'breached' : headroomCents <= safetyBufferCents ? 'blocked-at-limit' : 'within-loss-limits';
      return { status, headroomCents, dailyHeadroomCents, absoluteHeadroomCents };
    },
    phaseProgress({ closedProfitCents, verifiedTradingDays, recordedProfitCents, quickStrikeProfitCents }) {
      if (phase === 'funded') throw new Error('Challenge progress requires a challenge phase');
      integer(closedProfitCents, 'closed profit');
      integer(verifiedTradingDays, 'verified trading days', 0);
      integer(recordedProfitCents, 'recorded profit');
      integer(quickStrikeProfitCents, 'quick strike profit', 0);
      return {
        targetMet: closedProfitCents >= phaseTargetCents,
        tradingDaysMet: verifiedTradingDays >= tradingDays,
        quickStrikeWithinLimit: recordedProfitCents > 0
          ? BigInt(quickStrikeProfitCents) * BigInt(official.denominator) <
            BigInt(recordedProfitCents) * BigInt(official.quickStrike.shareBps)
          : null,
      };
    },
    rewardProgress(input) {
      if (phase !== 'funded') throw new Error('Reward progress requires the funded phase');
      const profit = integer(input.cycleProfitCents, 'cycle profit');
      if (profit <= 0) return false;
      if (payout.option === 'standard') {
        if (typeof input.firstCycle !== 'boolean' || input.elapsedUnit !== payout.unit) {
          throw new Error('Supply account-confirmed cycle and elapsed unit');
        }
        return integer(input.elapsedDays, 'cycle age', 0) >= (input.firstCycle ? payout.firstCycle : payout.laterCycle);
      }
      if (payout.option === 'profitableDays') {
        return input.verifiedDayProfitsCents.filter((amount) => integer(amount, 'day profit') >= payout.minimumDayCents).length >= payout.days;
      }
      const best = integer(input.bestDayCents, 'best day profit', 0);
      return profit >= payout.growthCents &&
        BigInt(best) * BigInt(official.denominator) <= BigInt(profit) * BigInt(payout.maximumBestDayShareBps);
    },
  };
}
