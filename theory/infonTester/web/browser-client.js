// One worker per page. Other pages on this origin can import request to run the tester.
let worker;
let serial = 0;
const pending = new Map();

export function request(path, params = {}, body) {
  if (!worker) {
    worker = new Worker(new URL("./browser-worker.js", import.meta.url), {type: "module"});
    worker.onmessage = ({data}) => {
      const call = pending.get(data.id);
      pending.delete(data.id);
      if (data.error) call.reject(new Error(data.error));
      else call.resolve(data.result);
    };
    worker.onerror = event => {
      for (const call of pending.values()) call.reject(new Error(event.message || "The Python worker stopped."));
      pending.clear();
      worker.terminate();
      worker = null;
    };
  }
  const id = ++serial;
  return new Promise((resolve, reject) => {
    pending.set(id, {resolve, reject});
    worker.postMessage({id, path, params, body});
  });
}
