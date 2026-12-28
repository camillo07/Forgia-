"""Calorie del cardio e pesi del riscaldamento: qui si controllano i VALORI, non solo che l'app non si rompa."""
import asyncio
from playwright.async_api import async_playwright
from testlib import setup_fake
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        await setup_fake(ctx); pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(700)
        await pg.fill('#ob-name', 'Mattia'); await pg.click('input[value="ppl"]'); await pg.click('[data-a="finishOnboard"]'); await pg.wait_for_timeout(500)
        k = await pg.evaluate("""() => { S.nutri = Object.assign(defaultNutri(), { weight: 75, age: 25, sex: 'm', height: 178 });
          S.customEx.push({ id: 'cx1', n: 'Corsa al parco', p: [], s: [], e: 'other', c: 'cardio' }, { id: 'cx2', n: 'Spinning', p: [], s: [], e: 'other', c: 'cardio' });
          const f = (id, s, mt = 'dist') => kcalWorkout({ start: 0, end: 0, ex: [{ id, mt, sets: [{ done: true, t: 'n', ...s }] }] }).net;
          return { bike: f('Bicycling_Stationary', { km: 20, min: 40 }), bikeKm: f('Bicycling_Stationary', { km: 20 }), bikeMin: f('Bicycling_Stationary', { min: 40 }),
            bikeTime: f('Bicycling_Stationary', { sec: 2400 }, 'time'), row: f('Rowing_Stationary', { km: 5, min: 25 }), ell: f('Elliptical_Trainer', { km: 6, min: 40 }),
            run: f('Running_Treadmill', { km: 5, min: 30 }), runKm: f('Running_Treadmill', { km: 5 }), walk: f('Walking_Treadmill', { km: 4, min: 48 }), walkMin: f('Walking_Treadmill', { min: 48 }),
            typo: f('Running_Treadmill', { km: 50, min: 30 }), cRun: f('cx1', { km: 5, min: 30 }), cSpin: f('cx2', { km: 20, min: 40 }) }; }""")
        print('kcal', k)
        lim = { 'bike': (250, 400), 'bikeKm': (300, 480), 'bikeMin': (250, 400), 'bikeTime': (230, 400), 'row': (150, 260), 'ell': (150, 280), 'run': (330, 460), 'runKm': (330, 460), 'walk': (120, 260), 'walkMin': (120, 260), 'typo': (330, 1000), 'cRun': (330, 460), 'cSpin': (200, 400) }
        for n, (lo, hi) in lim.items(): assert lo <= k[n] <= hi, f'{n}: {k[n]} fuori da {lo}-{hi}'
        # allenamento vero, toccando lo schermo: storico con riscaldamento sbagliato a 80 kg
        await pg.evaluate("""() => { const D = 864e5, id = 'Barbell_Squat', o = t => ({ t, kg: 80, r: 8, done: true });
          S.workouts = [{ id: 'old', name: 'x', start: Date.now() - 3 * D, end: Date.now() - 3 * D + 36e5, ex: [{ id, mt: 'wr', sets: [o('w'), o('n'), o('n')] }] }];
          const s = t => ({ t, kg: null, r: null, rir: null, ta: 8, tb: 10, done: false });
          S.active = { id: 'now', name: 'Prova', start: Date.now(), restEnd: 0, restTotal: 0, note: '', ex: [{ id, mt: 'wr', rmin: 8, rmax: 10, rir: 2, rest: 60, note: '', sets: [s('w'), s('w'), s('n'), s('n')] }] };
          save(); openWorkout(); }"""); await pg.wait_for_timeout(500)
        ph = '''() => [...document.querySelectorAll('.set-row input[data-f="kg"]')].map(i => i.value || i.placeholder)'''
        kg = await pg.evaluate(ph); print('pesi', kg); sg = await pg.inner_text('.sugg'); print('consiglio', sg.replace('\n', ' | '))
        n = [float(v.replace(',', '.')) for v in kg]; assert n[0] < n[1] < n[2] == n[3] == 80, kg
        assert 'serie di lavoro' in sg.lower()
        await pg.locator('.chk').nth(0).click(); await pg.wait_for_timeout(300)
        kg2 = await pg.evaluate(ph); print('dopo la prima', kg2); assert kg2 == kg, 'il secondo riscaldamento deve restare a salire'
        await pg.locator('.chk').nth(1).click(); await pg.wait_for_timeout(300)
        sg = await pg.inner_text('.sugg'); print('finito il riscaldamento', sg.replace('\n', ' | ')); assert 'serie di lavoro' not in sg.lower() and '80' in sg
        # cambiare tipo dal menu vero toglie il peso di lavoro; una serie aggiunta dopo un riscaldamento non ne eredita il peso
        await pg.evaluate("() => { const e = S.active.ex[0]; e.sets[2].kg = 80; save(); renderLayers(); }")
        await pg.locator('[data-a="setMenu"]').nth(2).click(); await pg.wait_for_timeout(300); await pg.locator('.sheet >> text="Riscaldamento"').first.click(); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => { const e = S.active.ex[0]; return [e.sets[2].t, e.sets[2].kg] }"); print('cambio tipo', r); assert r == ['w', None]
        r = await pg.evaluate("() => { const e = S.active.ex[0]; e.sets = [{ t: 'w', kg: 40, r: 8, done: true }]; A.addSet({ dataset: { ei: 0 } }); return [e.sets[1].t, e.sets[1].kg] }"); print('serie aggiunta', r); assert r == ['n', None]
        print('errors', errs); await b.close()
asyncio.run(main())
