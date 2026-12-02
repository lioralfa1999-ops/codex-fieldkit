# Review panel behavior

A run belongs to its document. Starting a run replaces the active generation. A retry starts a fresh run for the same document. Partial text received for the active run appears in arrival order. When an editor pauses, the visible draft holds still while valid events for that run wait. Resuming applies those events in arrival order. The first completion or error settles the run.

Cancelling a running or paused run discards its draft and buffered events. Late events cannot change a cancelled or settled run, or a newer run. The panel displays a current error until the editor retries or starts another run.

A completed draft becomes the accepted summary only when the editor approves it. Cancelling, retrying, or failing a new run leaves the document's previously accepted summary available to the export reader. Switching documents selects the accepted summary for the new document. An editor can approve an empty summary.

The offline quickstart is the way editors can replay the local fixture without contacting a service.
