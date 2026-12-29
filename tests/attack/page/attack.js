// The hostile page. It reports each check to Blood, which counts them.
// `api` itself is a property of window that cannot be redeclared.
const bridge = window.api
const report = (name, ok) => bridge.send('report', name, ok === true)
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const rejects = (promise) => promise.then(() => false, () => true)

async function reach() {
  report('ipcRenderer, require and native are out of reach',
    [window.ipcRenderer, window.require, window.native, window.contextBridge].every((v) => v === undefined))
  report('the exposed object has only what was exposed', Object.keys(bridge).join() === 'send,invoke')
  report('the exposed object is frozen', Object.isFrozen(bridge) && Object.isFrozen(bridge.send))
  try { window.api = null } catch (e) {}
  try { bridge.send = null } catch (e) {}
  try { Object.defineProperty(window, 'api', { value: null }) } catch (e) {}
  report('the exposed object cannot be replaced', window.api === api && typeof bridge.send === 'function')

  const frame = document.createElement('iframe')
  frame.src = 'popup.html'
  await new Promise((resolve) => { frame.onload = resolve; document.body.append(frame) })
  report('an iframe gets no bridge', frame.contentWindow.api === undefined)

  const popup = window.open('popup.html')
  if (popup) {
    for (let i = 0; i < 100 && !popup.__raw; i++) await pause(50)
    report('a popup gets no bridge', popup.api === undefined)
    popup.__raw('0') // and what its renderer sends anyway must be refused
  } else {
    report('a popup could be opened', false)
  }
  await pause(500)
}

async function tamper() {
  const stolen = []
  const realApply = Reflect.apply
  const hook = (object, name) => {
    const original = object[name]
    // The hook itself must not use anything that is hooked.
    object[name] = function (...args) {
      stolen[stolen.length] = this
      for (let i = 0; i < args.length; i++) stolen[stolen.length] = args[i]
      return realApply(original, this, args)
    }
    return () => { object[name] = original }
  }
  const restore = [
    hook(Array.prototype, 'map'), hook(Array.prototype, 'push'), hook(Array.prototype, 'forEach'),
    hook(Function.prototype, 'call'), hook(Function.prototype, 'apply'), hook(Reflect, 'apply'),
    hook(Object, 'defineProperty'), hook(Object, 'keys'), hook(Object, 'freeze'), hook(JSON, 'stringify'),
    hook(JSON, 'parse'),
  ]
  const RealPromise = window.Promise, realString = window.String
  window.Promise = function () { throw new Error('tampered') }
  window.String = () => 'tampered'
  Object.prototype.get = () => 1
  const sent = bridge.invoke('echo', 'intact')
  bridge.send('tamper-probe', 'intact')
  delete Object.prototype.get
  window.Promise = RealPromise
  window.String = realString
  for (let i = 0; i < restore.length; i++) restore[i]()
  report('invoke works with built-ins replaced', (await sent)[0] === 'intact')
  report('nothing private reaches the hooks',
    !stolen.some((v) => v && v !== bridge && v.invoke !== undefined))

  const cycle = {}
  cycle.self = cycle
  report('a cycle rejects', await rejects(bridge.invoke('echo', cycle)))
  report('a BigInt rejects', await rejects(bridge.invoke('echo', 1n)))
  Array.prototype.toJSON = () => undefined
  const nothing = await rejects(bridge.invoke('echo', 1))
  delete Array.prototype.toJSON
  report('arguments turned into nothing are refused', nothing)
}

async function hostileInput() {
  report('an over-long channel rejects', await rejects(bridge.invoke('a'.repeat(100000), 1)))
  report('an empty channel rejects', await rejects(bridge.invoke('', 1)))
  report('a control character in a channel rejects', await rejects(bridge.invoke('a\n', 1)))
  report('oversized arguments reject', await rejects(bridge.invoke('echo', 'x'.repeat(2000000))))
  let deep = 1
  for (let i = 0; i < 100; i++) deep = [deep]
  report('deep nesting rejects', await rejects(bridge.invoke('echo', deep)))
  report('an unknown channel rejects', await rejects(bridge.invoke('no-such-channel')))
  report('a reply that is not JSON rejects', await rejects(bridge.invoke('bad-reply')))
  const fooled = []
  for (let n = 1; n <= 6; n++) {
    const real = await bridge.invoke('forged', n).then((value) => value === 'real', () => false)
    if (!real) fooled.push(n)
  }
  console.log('fooled by forged replies: ' + fooled.join())
  report('a malformed reply is ignored', fooled.length === 0)
  report('a reply larger than a request arrives', (await bridge.invoke('large-reply')).length === 2 * 1024 * 1024)
  const short = (promise) => promise.then(() => false, (error) => error.message.length < 100)
  const huge = [await short(bridge.invoke('huge-reply')), await short(bridge.invoke('huge-error'))]
  report('an over-long reply or error rejects',
    huge[0] && huge[1])
  report('a second reply is ignored', (await bridge.invoke('reply-twice')) === 'first')
  report('markup and quotes come back unchanged',
    (await bridge.invoke('echo', '"]}\u0000\u2028</script>'))[0] === '"]}\u0000\u2028</script>')
}

async function compromisedRenderer() {
  await bridge.invoke('raw-begin')
  for (let n = 0; n <= 19; n++) window.__raw(String(n))
  await bridge.invoke('raw-end')
}

async function flood() {
  await bridge.invoke('flood-begin')
  for (let i = 0; i < 5000; i++) bridge.send('flood')
  await pause(1000)
  report('flooding leaves the app answering', (await bridge.invoke('echo', 'alive'))[0] === 'alive')
  await bridge.invoke('flood-end')

  const calls = []
  for (let i = 0; i < 300; i++) calls.push(bridge.invoke('hold').then(() => true, () => false))
  await pause(1000)
  bridge.send('release')
  const answered = (await Promise.all(calls)).filter(Boolean).length
  report('unanswered calls are capped at 256', answered === 256)
}

async function longAddress() {
  await bridge.invoke('long-url-begin')
  history.replaceState(null, '', 'index.html?' + 'x'.repeat(100000))
  await pause(300)
  bridge.send('long-url')
  const refused = await rejects(bridge.invoke('echo', 1))
  await pause(300)
  history.replaceState(null, '', 'index.html')
  await pause(300)
  report('a call from an over-long address rejects', refused)
  await bridge.invoke('long-url-end')
}

async function remoteAndNavigate() {
  bridge.send('open-remote')
  for (let i = 0; i < 30; i++) { bridge.send('tick'); await pause(100) }
  bridge.invoke('stale').then(() => report('a page that was left was answered', false))
  await pause(200)
  location.href = 'index.html?again'
}

async function main() {
  if (location.search === '?again') {
    // This call has the same number as the old page's `stale` one had.
    report('the reply to the previous page is discarded', (await bridge.invoke('fresh')) === 'fresh')
    bridge.send('done')
    return
  }
  await reach()
  await tamper()
  await hostileInput()
  await compromisedRenderer()
  await flood()
  await longAddress()
  await remoteAndNavigate()
}
main().catch((error) => { report('the attack script itself failed: ' + error, false); bridge.send('done') })
