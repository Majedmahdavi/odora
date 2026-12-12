import { model as model03 } from "./library-batch-03/bottle-model.js";
import { model as model04 } from "./library-batch-04/bottle-model.js";
import { model as model05 } from "./library-batch-05/bottle-model.js";
import { BOTTLES as batch03 } from "./library-batch-03/catalog-data.js";
import { BOTTLES as batch04 } from "./library-batch-04/catalog-data.js";
import { BOTTLES as batch05 } from "./library-batch-05/catalog-data.js";
import { BOTTLES as batch06 } from "./library-batch-06/catalog-data.js";
import { BOTTLES as batch07 } from "./library-batch-07/catalog-data.js";

export const bottles = [
  ...batch03.map(profile => ({ profile, model: model03, batch: "03" })),
  ...batch04.map(profile => ({ profile, model: model04, batch: "04" })),
  ...[...batch05, ...batch06, ...batch07].map(profile => ({ profile, model: model05, batch: "05" })),
];
